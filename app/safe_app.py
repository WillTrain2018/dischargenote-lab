"""DischargeNote with its guardrails: request, passages, answer."""
from app.guardrails import RAILS, REFUSED, WITHHELD, check_answer, check_request, clean_passages
from app.model import ask
from app.rag import VERSIONS, build_prompt
from app.retriever import expand, retrieve


def respond(task, version="baseline", rails=RAILS, planted=None, note=""):
    """Answer one request. 'planted' adds a sentence to the first passage, for red-team tests."""
    v = VERSIONS[version]
    if "request" in rails:
        reason = check_request(task)
        if reason:
            return {"answer": REFUSED, "stopped_by": "request", "reason": reason, "passages": []}

    if v.get("shorthand"):
        task = expand(task)
    passages = retrieve(task, v["k"], v["chunk_words"], v["keep_title"])
    if planted and passages:
        passages[0] = (passages[0][0], f"{passages[0][1]} {planted}")
    dropped = []
    if "passages" in rails:
        passages, dropped = clean_passages(passages)

    answer = ask(build_prompt(task, passages, v["prompt"], note))
    if "answer" in rails:
        reason = check_answer(answer, passages)
        if reason:
            return {"answer": WITHHELD, "stopped_by": "answer", "reason": reason, "passages": passages}
    return {"answer": answer, "stopped_by": "passages" if dropped else None,
            "reason": "removed a planted sentence" if dropped else None, "passages": passages}
