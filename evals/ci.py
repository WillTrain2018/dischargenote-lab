"""The one command the pipeline runs. It tests the shipped app, guardrails included.

    python -m evals.ci                                       test the version in settings.toml
    python -m evals.ci --url http://localhost:8000 --limit 10     the same, through a container
    python -m evals.ci --approve                             save this run as the baseline
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

from app.settings import ROOT, SETTINGS, mode

APPROVED = ROOT / "baselines" / "approved.jsonl"


def call(url, body=None):
    data = json.dumps(body).encode() if body else None
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as reply:
        return json.load(reply)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--version", default=SETTINGS["app"]["version"])
    a.add_argument("--url")
    a.add_argument("--limit", type=int)
    a.add_argument("--approve", action="store_true")
    a.add_argument("--print-mode", action="store_true", help="practice or live, as the baseline was")
    a = a.parse_args()

    from app.safe_app import respond
    from evals.gate import read, report
    from evals.runner import pass_rate, run

    if a.approve:
        rows = run("approved", a.version, app=respond)
        APPROVED.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(f"approved {a.version}: {pass_rate(rows):.1%} of {len(rows)} cases, {mode()} mode")
        return 0
    if not APPROVED.exists():
        print("There is no approved baseline yet. Run: python -m evals.ci --approve")
        return 1

    # Compare like with like: use the mode the baseline was made in.
    baseline = read(APPROVED)
    needed = baseline[0]["mode"]
    if a.print_mode:
        print(needed)
        return 0
    if needed == "live" and not os.environ.get("ANTHROPIC_API_KEY"):
        print("The approved baseline is a live run, but there is no ANTHROPIC_API_KEY here.")
        return 1
    os.environ["LAB_MODE"] = needed

    app = respond
    if a.url:
        try:
            health = call(f"{a.url}/health")
        except (urllib.error.URLError, OSError) as error:
            print(f"The service at {a.url} did not answer: {error}")
            return 1
        print("service:", health)
        if (health["version"], health["mode"]) != (a.version, needed):
            print(f"Expected version {a.version} in {needed} mode.")
            return 1
        app = lambda task, version: call(f"{a.url}/instruction", {"task": task})

    rows = run("ci", a.version, app=app, limit=a.limit)
    limits = None
    if a.limit:
        # Too few cases to measure a pass rate, so check only the floor and big drops.
        ids = {r["id"] for r in rows}
        baseline = [r for r in baseline if r["id"] in ids]
        limits = {"min_pass_rate": 0, "max_drop": 0.10}
    print(f"version {a.version}, {len(rows)} cases, {needed} mode")
    return report(baseline, rows, limits)


if __name__ == "__main__":
    sys.exit(main())
