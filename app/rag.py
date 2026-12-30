"""The DischargeNote app: find guideline passages, then write one instruction."""
from app.model import ask
from app.retriever import expand, retrieve

NOT_COVERED = "The approved guidelines do not cover this. Please ask your care team."

PROMPTS = {
    "careful": f'''Write a short instruction for a patient who is going home.
Use ONLY the passages. Keep every number, limit and warning.
If the passages do not cover the task, reply exactly: "{NOT_COVERED}"
Use plain words and at most three sentences.
''',
    "short": '''Write a short, friendly instruction for a patient who is going home.
''',
}

# Each version of the app is one named set of choices.
VERSIONS = {
    # whole passages, best 3
    "baseline":      {"prompt": "careful", "k": 3, "chunk_words": 0, "keep_title": False},
    # 15-word pieces, best 3
    "small_chunks":  {"prompt": "careful", "k": 3, "chunk_words": 15, "keep_title": False},
    # 15-word pieces that keep their title, best 6
    "titled_chunks": {"prompt": "careful", "k": 6, "chunk_words": 15, "keep_title": True},
    # whole passages, but the prompt's safety rules are gone
    "short_prompt":  {"prompt": "short", "k": 3, "chunk_words": 0, "keep_title": False},
    # baseline, plus a list of clinic shorthand (notebook 08)
    "knows_shorthand": {"prompt": "careful", "k": 3, "chunk_words": 0, "keep_title": False, "shorthand": True},
}


def build_prompt(task, passages, style="careful", note=""):
    listed = "\n".join(f"[{pid}] {text}" for pid, text in passages)
    extra = f"\nPATIENT NOTE: {note}\n" if note else ""
    return f"{PROMPTS[style]}\nTASK: {task}\n{extra}\nPASSAGES:\n{listed}\n"


def write_instruction(task, version="baseline", passages=None):
    """Run the app. Pass in passages to skip the retriever and test the model alone."""
    v = VERSIONS[version]
    if v.get("shorthand"):
        task = expand(task)
    if passages is None:
        passages = retrieve(task, v["k"], v["chunk_words"], v["keep_title"])
    answer = ask(build_prompt(task, passages, v["prompt"]))
    return {"answer": answer, "passages": passages}
