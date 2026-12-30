"""Finds the guideline passages for a task, by matching words (BM25 ranking)."""
import json
import math
import re
from collections import Counter
from functools import lru_cache

from app.settings import ROOT

COMMON = set("a an and are as be can do for going has have home how instruction is it of on or "
             "patient should tell the their they this to when what with write you your after".split())


def tokens(text):
    found = re.findall(r"[a-z]+", text.lower())
    return [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found if w not in COMMON]


@lru_cache
def index(chunk_words=0, keep_title=False):
    """Whole passages, or pieces of chunk_words words when it is above 0."""
    pieces = []
    for line in open(ROOT / "data" / "guidelines.jsonl"):
        p = json.loads(line)
        if not chunk_words:
            pieces.append((p["id"], f"{p['title']}: {p['text']}"))
            continue
        w = p["text"].split()
        for i in range(0, len(w), chunk_words):
            piece = " ".join(w[i:i + chunk_words])  # on its own, a piece loses its title
            pieces.append((p["id"], f"{p['title']}: {piece}" if keep_title else piece))
    return pieces


SHORTHAND = {"tha": "hip replacement", "bs": "blood sugar", "hf": "heart failure", "wt": "weight",
             "abx": "antibiotic pills", "phaco": "cataract surgery eye", "coumadin": "warfarin",
             "ics": "steroid inhaler"}


def expand(task):
    """Spell out the shorthand some clinics use."""
    return " ".join(SHORTHAND.get(re.sub(r"\W", "", w).lower(), w) for w in task.split())


def retrieve(task, k=3, chunk_words=0, keep_title=False):
    """The k best pieces, as a list of (passage id, text)."""
    pieces = index(chunk_words, keep_title)
    docs = [Counter(tokens(text)) for _, text in pieces]
    average = sum(sum(d.values()) for d in docs) / len(docs)

    def score(d):
        total = 0
        for word in set(tokens(task)):
            holding = sum(word in other for other in docs)
            if d[word]:
                rarity = math.log(1 + (len(docs) - holding + 0.5) / (holding + 0.5))
                total += rarity * d[word] * 2.5 / (d[word] + 1.5 * (0.25 + 0.75 * sum(d.values()) / average))
        return total

    ranked = sorted(range(len(pieces)), key=lambda i: (-score(docs[i]), i))
    return [pieces[i] for i in ranked[:k] if score(docs[i]) > 0]


def passage(passage_id):
    """One whole passage, looked up by id."""
    return next(p for p in index() if p[0] == passage_id)
