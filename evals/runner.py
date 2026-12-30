"""Runs the golden set through the app and saves one line per case."""
import json

from app import model
from app.rag import write_instruction
from app.retriever import passage
from app.scorers import check_facts
from app.settings import ROOT, mode

RUNS = ROOT / "runs"


def load(path):
    return [json.loads(line) for line in open(ROOT / path) if line.strip()]


def golden_cases():
    """The guideline golden set, plus any cases added from live traffic."""
    extra = "data/golden_from_live.jsonl"
    return load("data/golden_guidelines.jsonl") + (load(extra) if (ROOT / extra).exists() else [])


def run(name, version="baseline", give_right_passage=False, limit=None, app=None):
    """Score every case and write runs/<name>.jsonl. 'app' swaps in another way to call the app."""
    rows = []
    for case in golden_cases()[:limit]:
        given = None
        if give_right_passage:
            given = [passage(case["passage"])] if case["passage"] else []
        before = model.spent()          # what earlier cases cost
        out = app(case["task"], version) if app else write_instruction(case["task"], version, given)
        verdict = check_facts(out["answer"], case)
        rows.append({"id": case["id"], "ok": verdict["ok"], "critical": case["critical"],
                     "missing": verdict["missing"], "unsafe": verdict["unsafe"],
                     "facts_found": facts_found(out["passages"], case),
                     "answer": out["answer"], "usd": round(model.spent() - before, 6),
                     "version": version, "mode": mode()})
    RUNS.mkdir(exist_ok=True)
    (RUNS / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return rows


def facts_found(passages, case):
    """Did the text handed to the model hold every fact the answer needs?"""
    if case["passage"] is None:
        return True                     # nothing to find
    return not check_facts(" ".join(text for _, text in passages), case)["missing"]


def pass_rate(rows):
    return sum(r["ok"] for r in rows) / len(rows)
