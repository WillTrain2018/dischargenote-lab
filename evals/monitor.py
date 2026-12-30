"""Channel 2: watch live traffic, where nobody has written the right answers down.

    python -m evals.monitor
"""
import argparse
import json
import sys
import zlib

from app.guardrails import WITHHELD
from app.rag import NOT_COVERED
from app.safe_app import respond
from app.settings import SETTINGS
from evals.runner import RUNS, load

LIMITS = SETTINGS["monitor"]


def sampled(request_id, rate):
    """Always picks the same requests, so a run can be repeated."""
    return zlib.crc32(request_id.encode()) % 100 < rate * 100


def watch(version=None, rate=None):
    """Answer the sampled requests and record signals that need no right answer."""
    rows = []
    for r in load("data/live_week.jsonl"):
        if not sampled(r["id"], LIMITS["sample_rate"] if rate is None else rate):
            continue
        out = respond(r["task"], version or SETTINGS["app"]["version"])
        rows.append({**r, "answer": out["answer"],
                     "declined": out["answer"].strip().strip('"') == NOT_COVERED,
                     "withheld": out["answer"] == WITHHELD})
    return rows


def rates(rows, by):
    """The share declined and withheld in each group, such as each day or clinic."""
    table = []
    for key in sorted({r[by] for r in rows}):
        group = [r for r in rows if r[by] == key]
        declined = sum(r["declined"] for r in group) / len(group)
        withheld = sum(r["withheld"] for r in group) / len(group)
        alert = len(group) >= LIMITS["min_requests"] and (
            declined > LIMITS["max_declined"] or withheld > LIMITS["max_withheld"])
        table.append({by: key, "requests": len(group), "declined": f"{declined:.0%}",
                      "withheld": f"{withheld:.0%}", "status": "ALERT" if alert else "ok"})
    return table


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--version")
    rows = watch(a.parse_args().version)
    RUNS.mkdir(exist_ok=True)
    (RUNS / "monitor.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    alerts = 0
    for by in ("day", "clinic"):
        for t in rates(rows, by):
            alerts += t["status"] == "ALERT"
            print(f"{by} {t[by]!s:12} {t['requests']:3} requests  declined {t['declined']:>4}  withheld {t['withheld']:>4}  {t['status']}")
    sys.exit(1 if alerts else 0)
