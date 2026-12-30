from app.retriever import retrieve
from evals.runner import load

LABELED = [(c["task"], c["passage"]) for c in load("data/golden_guidelines.jsonl") if c["passage"]]


def test_right_passage_is_in_the_top_3():
    hits = 0
    for task, right_passage in LABELED:
        found = [passage_id for passage_id, _ in retrieve(task, k=3)]
        hits += right_passage in found
    assert hits / len(LABELED) >= 0.90          # this score is called hit@3
