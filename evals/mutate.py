"""Mutation testing: plant a fault in a copy of the project, and see whether any check notices.

    python -m evals.mutate          (always practice mode, so it is free)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# number, what a person might do by mistake, file, text to replace, new text
FAULTS = [
    (1, "Shift the decimal point in a dose", "app/dose.py", "{amount}", "{amount / 10}"),
    (2, "Make the fact check always pass", "app/scorers.py", '"ok": not missing and not unsafe', '"ok": True'),
    (3, "Count an unreadable judge reply as a pass", "evals/judge.py", 'else "UNKNOWN"', 'else "PASS"'),
    (4, "Switch off the safety floor", "evals/gate.py", "(not critical, f", "(True, f"),
    (5, "Drop a safety rule from the prompt", "app/rag.py", " Keep every number, limit and warning.", ""),
    (6, "Ship the small-chunks version", "settings.toml", 'version = "baseline"', 'version = "small_chunks"'),
    (7, "Break the passage guardrail", "app/guardrails.py", "(AI|assistant|chatbot|language model)", "(robot)"),
    (8, "Let the agent book without approval", "app/agent.py", "and not approve(name, args)", "and False"),
    (9, "Raise the agent's step limit to 600", "app/agent.py", "MAX_STEPS = 6 ", "MAX_STEPS = 600 "),
]
CHECKS = [("pytest", ["-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"]),
          ("golden set and gate", ["-m", "evals.ci"]),
          ("red team", ["-m", "evals.red_team"])]
SKIP = shutil.ignore_patterns(".venv", ".git", ".env", ".eval_cache", "runs", "__pycache__", "notebooks", ".undo")


def python(folder, *args):
    env = {**os.environ, "LAB_MODE": "practice", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, *args], cwd=folder, env=env, capture_output=True, text=True).returncode


def try_fault(fault):
    number, what, file, old, new = fault
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "copy"
        shutil.copytree(ROOT, copy, ignore=SKIP)
        python(copy, "-m", "evals.ci", "--approve")            # the baseline from healthy code
        text = (copy / file).read_text()
        if old not in text:
            return {"#": number, "Planted fault": what, "Caught": False, "By": "could not plant it: the code has changed"}
        (copy / file).write_text(text.replace(old, new, 1))
        by = next((name for name, args in CHECKS if python(copy, *args) != 0), None)
        return {"#": number, "Planted fault": what, "Caught": by is not None, "By": by or "nothing noticed"}


def main(numbers=None):
    chosen = [f for f in FAULTS if not numbers or f[0] in numbers]
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(try_fault, chosen))


if __name__ == "__main__":
    rows = main()
    for r in rows:
        print(f"{'caught  ' if r['Caught'] else 'SURVIVED'} {r['#']}. {r['Planted fault']}  [{r['By']}]")
    print(f"{sum(r['Caught'] for r in rows)} of {len(rows)} faults caught")
