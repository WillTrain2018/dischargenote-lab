"""Compare a candidate run with the baseline. Exit code 0 releases, 1 blocks.

    python -m evals.gate baselines/approved.jsonl runs/candidate.jsonl
"""
import json
import sys

from app.settings import SETTINGS
from evals.runner import pass_rate


def read(path):
    return [json.loads(line) for line in open(path) if line.strip()]


def decide(baseline, candidate, limits=None):
    """Returns (released?, list of (passed?, text), newly failing ids)."""
    limits = limits or SETTINGS["gate"]
    shared = {r["id"] for r in baseline}
    if not baseline or not shared <= {r["id"] for r in candidate}:
        return False, [(False, "the candidate run is missing cases that the baseline has")], []
    new = pass_rate(candidate)
    # Newly added cases count toward the pass rate, but can't be compared with the baseline.
    change = pass_rate([r for r in candidate if r["id"] in shared]) - pass_rate(baseline)
    critical = [r["id"] for r in candidate if r["critical"] and not r["ok"]]
    was_ok = {r["id"] for r in baseline if r["ok"]}
    newly = [r["id"] for r in candidate if not r["ok"] and r["id"] in was_ok]
    checks = [
        (not critical, f"floor: critical cases failing: {', '.join(critical) or 'none'}"),
        (-change <= limits["max_drop"] + 1e-9,
         f"gate:  change from baseline {change * 100:+.1f} points (at most {limits['max_drop'] * 100:.0f} down)"),
    ]
    if limits["min_pass_rate"]:
        checks.insert(1, (new >= limits["min_pass_rate"],
                          f"gate:  pass rate {new:.1%} (at least {limits['min_pass_rate']:.0%})"))
    return all(ok for ok, _ in checks), checks, newly


def report(baseline, candidate, limits=None):
    """Print the decision and return the exit code."""
    released, checks, newly = decide(baseline, candidate, limits)
    for ok, text in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {text}")
    print("newly failing:", ", ".join(newly) or "none")
    print("RESULT:", "RELEASE" if released else "BLOCKED")
    return 0 if released else 1


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m evals.gate <baseline.jsonl> <candidate.jsonl>")
    baseline, candidate = read(sys.argv[1]), read(sys.argv[2])
    if {r["mode"] for r in baseline} != {r["mode"] for r in candidate}:
        sys.exit("One run is practice and the other is live. Compare runs of the same kind.")
    sys.exit(report(baseline, candidate))
