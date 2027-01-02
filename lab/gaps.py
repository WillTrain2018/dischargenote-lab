"""Guided gaps: parts of the code that you write, with a test, hints and a way to catch up.

    python -m lab.gaps start 11       open a practice branch and take out the solutions
    python -m lab.gaps catch-up 11a   put one solution back
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAPS = json.loads((ROOT / "lab" / "gaps.json").read_text(encoding="utf-8"))
SEEN = ROOT / ".hints.json"


def _pattern(gap):
    return re.compile(rf"( *# --- gap {gap} ---\n)(.*?)( *# --- end {gap} ---)", re.S)


def read_gap(gap):
    return _pattern(gap).search((ROOT / GAPS[gap]["file"]).read_text(encoding="utf-8"))[2]


def write_gap(gap, code):
    file = ROOT / GAPS[gap]["file"]
    text = file.read_text(encoding="utf-8")
    if not _pattern(gap).search(text):
        raise SystemExit(f"The marker lines for gap {gap} are missing from {GAPS[gap]['file']}. "
                         "Undo your last edit there, and keep both marker lines.")
    file.write_text(_pattern(gap).sub(lambda m: m[1] + code + m[3], text), encoding="utf-8")


def line_of(gap):
    lines = (ROOT / GAPS[gap]["file"]).read_text(encoding="utf-8").splitlines()
    return next(i for i, line in enumerate(lines, 1) if f"gap {gap} ---" in line)


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def start(notebook):
    """Move to branch practice-<notebook> and open its gaps. Safe to run again."""
    branch = f"practice-{notebook}"
    if _git("rev-parse", "--git-dir").returncode == 0:
        if _git("branch", "--show-current").stdout.strip() == branch:
            return print(f"You are already on {branch}. Your work is as you left it.")
        exists = _git("rev-parse", "-q", "--verify", f"refs/heads/{branch}").returncode == 0
        moved = _git("switch", branch) if exists else _git("switch", "-c", branch)
        if moved.returncode:
            return print("Git could not change branch:\n" + moved.stderr.strip())
        if exists:
            return print(f"Welcome back to {branch}. Your saved work is here.")
        print(f"You are now on a new branch, {branch}. main still has the working code.")
    else:
        print("This folder isn't a Git repo, so there is no practice branch. The gaps open here.")
    SEEN.unlink(missing_ok=True)
    mine = [g for g in GAPS if g.startswith(str(notebook))]
    for gap in mine:
        write_gap(gap, GAPS[gap]["stub"])
    print(f"{len(mine)} gaps opened: " + ", ".join(mine))


def hint(gap):
    """Show one more hint each time. Returns the hints so far."""
    try:
        seen = json.loads(SEEN.read_text())
    except (OSError, ValueError):
        seen = {}
    seen[gap] = min(seen.get(gap, 0) + 1, len(GAPS[gap]["hints"]))
    SEEN.write_text(json.dumps(seen))
    return GAPS[gap]["hints"][:seen[gap]]


def catch_up(gap):
    write_gap(gap, GAPS[gap]["solution"])
    print(f"Gap {gap} now holds the lab's solution. Read it in {GAPS[gap]['file']}, line {line_of(gap)}.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "start":
        start(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "catch-up" and sys.argv[2] in GAPS:
        catch_up(sys.argv[2])
    else:
        sys.exit(__doc__)
