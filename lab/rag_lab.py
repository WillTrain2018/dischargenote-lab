"""Extra notebook helpers for the RAG operations notebooks."""
from lab.start import *
from lab.start import _show
from lab import gaps as _gaps


def start_database():
    """Start the lab's PostgreSQL in Docker and wait until it is ready."""
    import psycopg
    from ragops.db import URL
    try:
        psycopg.connect(URL, connect_timeout=2).close()
        print("The lab database is already running.")
    except psycopg.OperationalError:
        try:
            run("docker compose up -d --wait")
        except FileNotFoundError:
            return note("The docker command was not found. Start Docker Desktop, then open Settings, Resources, "
                        "WSL integration and switch on your Ubuntu. Then run this cell again.", False)
    from ragops.db import connect
    db = connect()
    db.execute("CREATE EXTENSION IF NOT EXISTS vector")
    version = db.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()[0]
    print(f"Connected. pgvector {version}")
    return db


def sql(query, *values):
    """Run one SQL query on the lab database and show the rows."""
    from ragops.db import connect
    import psycopg
    db = connect()
    try:
        result = db.execute(query, values or None)
        names = [c.name for c in result.description] if result.description else []
        rows = [dict(zip(names, ["NULL" if v is None else v for v in row])) for row in result] if names else []
        table(rows) if rows else print("no rows" if names else "done")
    except psycopg.Error as error:
        note(f"The database could not run that: {str(error).strip().splitlines()[0]}", False)
    finally:
        db.close()


def start_gaps(notebook):
    _gaps.start(notebook)


def gap(name):
    """Show where a gap is and what to do."""
    g = _gaps.GAPS[name]
    _show(f"<b>Gap {name}: {html.escape(g['name'])}</b><br>"
          f"1. Open <code>{g['file']}</code> and go to line {_gaps.line_of(name)}.<br>"
          f"2. Write your code between the two marker lines. Keep both markers.<br>"
          f"3. Save the file, then run <code>test_gap(\"{name}\")</code>.<br>"
          f"Stuck? Run <code>hint(\"{name}\")</code>, up to three times.", BLUE)


def _passes(name):
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "--color=no", "--tb=short", "-p", "no:cacheprovider", _gaps.GAPS[name]["test"]],
                          cwd=ROOT, capture_output=True, text=True)


def test_gap(name):
    """Run the gap's tests. Shows what each failing test wanted."""
    r = _passes(name)
    if r.returncode == 0 and "skipped" in r.stdout:
        return note("The tests were skipped, because the lab database isn't running. Run start_database() first.", False)
    if r.returncode == 0:
        return note(f"Gap {name} is finished. {r.stdout.strip().splitlines()[-1]}", True)
    lines = [x.split("::", 1)[1] for x in r.stdout.splitlines() if x.startswith("FAILED")]
    print("Still failing:\n" + "\n".join("  " + x for x in lines) if lines else r.stdout[-1500:] + r.stderr[-500:])
    note(f"Gap {name} isn't finished yet. {r.stdout.strip().splitlines()[-1]}", False)


def hint(name):
    found = _gaps.hint(name)
    for i, text in enumerate(found, 1):
        _show(f"<b>Hint {i} of 3</b><br><span style='white-space:pre-wrap'>{html.escape(text)}</span>", BLUE, PANEL)
    if len(found) == 3:
        print(f'That was the last hint. To see the lab\'s answer and carry on, run catch_up("{name}").')


def catch_up(name):
    _gaps.catch_up(name)


def try_mistake(name):
    """Swap in a common mistake, show which test catches it, then put your code back."""
    g, mine = _gaps.GAPS[name], _gaps.read_gap(name)
    print(f"The mistake: {g['mistake']['what']}\n\n{g['mistake']['code'].rstrip()}\n")
    try:
        _gaps.write_gap(name, g["mistake"]["code"])
        out = _passes(name).stdout
    finally:
        _gaps.write_gap(name, mine)
    for line in out.splitlines():
        if line.startswith("FAILED"):
            print("Caught by", line.split("::")[-1].split(" - ")[0])
    print("Your own code is back in place.")


class StopHere(Exception):
    """Stops a cell without a long error message. The note above it says what to do."""
    def _render_traceback_(self):
        return []


def need(name):
    """Later lessons use earlier gaps, so check before going on."""
    if _passes(name).returncode:
        note(f"This lesson uses gap {name}, which isn't finished. Go back and finish it, "
             f'or run catch_up("{name}") to use the lab\'s answer.', False)
        raise StopHere(f"gap {name} isn't finished")
    print(f"Gap {name} is ready.")
