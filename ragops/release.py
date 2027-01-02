"""Decides whether a new index may go live, switches to it, and switches back.

    python -m ragops.release                 build from the guidelines, check, and report
    python -m ragops.release --switch        the same, then go live if every check passes
    python -m ragops.release --setup         start from fresh tables first (used in CI)
"""
import argparse
import sys
from datetime import date

from app.settings import ROOT, SETTINGS
from evals.runner import facts_found, load
from ragops.db import connect
from ragops.index import build, first_build, live_build, missing_documents, search, setup


def check_build(db, build_id):
    """Everything worth knowing about a build before it goes live."""
    status, embedding = db.execute("SELECT status, embedding FROM builds WHERE id = %s", (build_id,)).fetchone()
    out_of_date = db.execute("""
        SELECT p.doc_id || ' v' || p.version
        FROM passages p JOIN guidelines g USING (doc_id, version)
        WHERE p.build_id = %s AND (g.status <> 'current' OR g.expires_on <= %s)
        ORDER BY 1""", (build_id, date.today())).fetchall()
    cases = [c for c in load("data/golden_guidelines.jsonl") if c["passage"]]
    extra = "data/golden_index.jsonl"            # cases you add after an incident
    cases += load(extra) if (ROOT / extra).exists() else []
    lost = []
    for case in cases:                           # the golden set, used on retrieval alone
        found = [(doc_id, body) for doc_id, _, body, _ in search(db, case["task"], build_id=build_id)]
        if not facts_found(found, case):
            lost.append(case)
    return {
        "build": build_id,
        "finished": status != "building",
        "marked_bad": status == "bad",
        "embedding": embedding,
        "app_embedding": SETTINGS["rag"]["embedding"],
        "missing": missing_documents(db, build_id),
        "out_of_date": [row[0] for row in out_of_date],
        "facts_found": 1 - len(lost) / len(cases),
        "critical_lost": [c["id"] for c in lost if c["critical"]],
    }


def reasons_to_refuse(check, lowest=None):
    """Why this build must not go live, as a list of sentences. An empty list means go ahead."""
    lowest = SETTINGS["rag"]["min_facts_found"] if lowest is None else lowest
    reasons = []
    if not check["finished"]:
        reasons.append("the build did not finish")
    if check["marked_bad"]:
        reasons.append("this build was rolled back and marked bad")
    # --- gap 11c ---
    if check["embedding"] != check["app_embedding"]:
        reasons.append("the index and the app use different embedding versions")
    if check["missing"]:
        reasons.append("documents are missing: " + ", ".join(check["missing"]))
    if check["out_of_date"]:
        reasons.append("out-of-date guidelines are included: " + ", ".join(check["out_of_date"]))
    if check["critical_lost"]:
        reasons.append("critical cases lost their facts: " + ", ".join(check["critical_lost"]))
    if check["facts_found"] < lowest:
        reasons.append("too few cases find their facts")
    # --- end 11c ---
    return reasons


def switch(db, to_build, who, reason):
    """Make a build live, and record who did it and why. Both happen, or neither does."""
    from_build = live_build(db)
    # --- gap 11d ---
    with db.transaction():
        db.execute("UPDATE live_index SET build_id = %s", (to_build,))
        db.execute("INSERT INTO switch_log (from_build, to_build, who, reason) VALUES (%s, %s, %s, %s)",
                   (from_build, to_build, who, reason))
    # --- end 11d ---


def last_good_build(db):
    """The build to go back to: the most recent one that was live, isn't live now, and isn't bad."""
    # --- gap 11e ---
    row = db.execute("""
        SELECT l.from_build
        FROM switch_log l
        JOIN builds b ON b.id = l.from_build
        WHERE b.status <> 'bad'
          AND l.from_build <> %s
        ORDER BY l.id DESC
        LIMIT 1
    """, (live_build(db),)).fetchone()
    return row[0] if row else None
    # --- end 11e ---


def rollback(db, who, reason):
    """Mark the live build as bad and go back to the last good one."""
    bad, good = live_build(db), last_good_build(db)
    if good is None:
        raise RuntimeError("There is no good build to go back to.")
    with db.transaction():
        db.execute("UPDATE builds SET status = 'bad' WHERE id = %s", (bad,))
        switch(db, good, who, f"rollback from build {bad}: {reason}")
    return good


def report(check, reasons):
    print(f"build {check['build']}, embedding {check['embedding']}")
    print(f"  cases that find their facts: {check['facts_found']:.1%} "
          f"(at least {SETTINGS['rag']['min_facts_found']:.0%})")
    for reason in reasons:
        print(f"  [FAIL] {reason}")
    print("RESULT:", "REFUSED" if reasons else "OK TO GO LIVE")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--setup", action="store_true")
    a.add_argument("--switch", action="store_true")
    a.add_argument("--who", default="pipeline")
    a = a.parse_args()
    db = connect()
    if a.setup:
        db.execute("CREATE EXTENSION IF NOT EXISTS vector")
        setup(db)
        first_build(db)
    check = check_build(db, build(db, "release command"))
    reasons = reasons_to_refuse(check)
    report(check, reasons)
    if a.switch and not reasons:
        switch(db, check["build"], a.who, "passed every check")
        print("live index: build", live_build(db))
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
