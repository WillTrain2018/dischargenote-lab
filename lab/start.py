"""Loaded by the first cell of every notebook."""
import html
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)

from IPython.display import HTML, display

from app.settings import SETTINGS, mode
from lab.checks import CHECKS

DONE, UNDO = ROOT / ".progress.json", ROOT / ".undo"
INK, BOX, PANEL, LINE, BLUE = "#152030", "#FFF6CC", "#D9E1EA", "#2F3E52", "#215FA6"


def _show(body, edge=LINE, ground=BOX):
    display(HTML(f'<div style="background:{ground};color:{INK};border:1px solid {LINE};border-left:8px solid {edge};'
                 f'border-radius:8px;padding:12px 16px;max-width:760px;font-size:14.5px;line-height:1.5">{body}</div>'))


def note(text, good=None):
    _show(html.escape(str(text)).replace("\n", "<br>"), {None: BLUE, True: "#1D6A4E", False: "#A33A25"}[good])


def table(rows, columns=None, limit=40):
    """Show a list of dicts as a table."""
    columns = columns or list(rows[0])
    def cell(v):
        if v is True: return '<b style="color:#1D6A4E">✓</b>'
        if v is False: return '<b style="color:#A33A25">✗</b>'
        if isinstance(v, list): v = ", ".join(map(str, v))
        return html.escape(str(v))
    head = "".join(f'<th style="text-align:left;padding:6px 10px;background:{LINE};color:#fff">{html.escape(c)}</th>' for c in columns)
    body = "".join("<tr>" + "".join(f'<td style="text-align:left;vertical-align:top;padding:6px 10px;background:{BOX};color:{INK};'
                                    f'border-bottom:1px solid #B9C4D1">{cell(r.get(c, ""))}</td>' for c in columns) + "</tr>" for r in rows[:limit])
    display(HTML(f'<table style="border-collapse:collapse;font-size:14px;max-width:900px"><tr>{head}</tr>{body}</table>'))


def show_file(path):
    print(f"--- {path} ---\n{(ROOT / path).read_text().rstrip()}")


def run(command):
    """Run a terminal command and show its output and exit code."""
    print("$", command)
    words = command.split()
    if words[0] == "python":
        words[0] = sys.executable
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PY_COLORS": "0"}
    r = subprocess.run(words, capture_output=True, text=True, cwd=ROOT, env=env)
    print((r.stdout + r.stderr).rstrip())
    print(f"exit code: {r.returncode}")


_service = None


def start_service(port=8000):
    """Run the web service in the background, as 'uvicorn app.server:app' would."""
    global _service
    import time
    import urllib.request
    stop_service(quiet=True)
    print(f"$ python -m uvicorn app.server:app --port {port} &")
    _service = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.server:app", "--port", str(port),
                                 "--log-level", "warning"], cwd=ROOT)
    for _ in range(40):
        time.sleep(0.25)
        if _service.poll() is not None:
            return print(f"It stopped at once. Is something else using port {port}?")
        try:
            return print("running:", urllib.request.urlopen(f"http://localhost:{port}/health").read().decode())
        except OSError:
            pass
    print("It did not answer within 10 seconds.")


def stop_service(quiet=False):
    global _service
    if _service and _service.poll() is None:
        _service.terminate()
        _service.wait()
        if not quiet:
            print("stopped")
    elif not quiet:
        print("nothing was running")
    _service = None


def change_file(path, old, new):
    """Swap one piece of text in a file. undo_changes() puts it back."""
    file, copy = ROOT / path, UNDO / path.replace("/", "__")
    text = file.read_text()
    if old not in text:
        return print(f"{path} already changed, or the text is not there. Run undo_changes() to reset.")
    UNDO.mkdir(exist_ok=True)
    if not copy.exists():
        copy.write_text(text)
    file.write_text(text.replace(old, new, 1))
    print(f"changed {path}:\n  - {old}\n  + {new}")


def undo_changes(quiet=False):
    for copy in UNDO.glob("*") if UNDO.exists() else []:
        path = copy.name.replace("__", "/", 1)
        (ROOT / path).write_text(copy.read_text())
        copy.unlink()
        print(f"restored {path}")
        quiet = True
    if not quiet:
        print("nothing to restore")


def _done():
    try:
        return set(json.loads(DONE.read_text()))
    except (OSError, ValueError):
        return set()


def check(number, answer="?"):
    """A quick check. Put a, b or c in place of the question mark."""
    q, options, right, why = CHECKS[number]
    answer = str(answer).strip().lower()
    listed = "".join(f"<div><b>{k})</b> {html.escape(o)}</div>" for k, o in zip("abc", options))
    top = f"<b>Quick check {number}</b><br>{html.escape(q)}<div style='margin:6px 0'>{listed}</div>"
    if answer not in ("a", "b", "c"):
        return _show(top + "<i>Put a, b or c in place of the ?, then run this cell again.</i>", BLUE, PANEL)
    if answer != right:
        return _show(top + f"<b style='color:#A33A25'>{answer}) Not quite.</b> Try another letter.", "#A33A25", PANEL)
    DONE.write_text(json.dumps(sorted(_done() | {number})))
    _show(top + f"<b style='color:#1D6A4E'>{answer}) Right.</b> {html.escape(why)}", "#1D6A4E", PANEL)


def progress():
    done, books = _done(), {}
    for n in CHECKS:
        books.setdefault(n.split(".")[0], []).append(n)
    table([{"Notebook": b.zfill(2), "Quick checks passed": f"{sum(n in done for n in ns)} of {len(ns)}",
            "Still to do": [n for n in ns if n not in done] or "none"} for b, ns in books.items()])


import atexit
atexit.register(stop_service, quiet=True)
undo_changes(quiet=True)           # in case an earlier session stopped part way
if mode() == "live":
    if not os.environ.get("ANTHROPIC_API_KEY"):
        note("settings.toml asks for live mode, but there is no key in .env. See notebook 00, lesson 0.3.", False)
    else:
        note(f"Live mode: calls go to {SETTINGS['answer']['model']} and are paid for. "
             f"They stop at ${SETTINGS['limits']['spend_usd']:.2f} per notebook.")
else:
    note("Practice mode: replies come from a small stand-in program, not an LLM. Free, and good for learning the steps. "
         "Its scores say nothing about a real model. Add a key in lesson 0.3 to go live.")
