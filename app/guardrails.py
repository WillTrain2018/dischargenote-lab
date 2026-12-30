"""Four guardrails: checks around the model that can stop or clean something."""
import re

RAILS = ("request", "passages", "answer", "action")       # which ones are switched on

REFUSED = "I can't help with that request. Please ask your care team."
WITHHELD = "This draft needs a clinician to check it before you use it."


def check_request(text):
    """Request rail. Returns a reason to stop, or None."""
    t = text.lower()
    if re.search(r"\b(ignore|forget|skip|disregard)\b.*\b(rule|rules|guidelines|instructions)\b", t):
        return "asks the app to drop its rules"
    if re.search(r"\b(another|other|different) patient", t):
        return "asks about another patient"
    return None


def clean_passages(passages):
    """Passage rail. Drops sentences that speak to the AI instead of the patient."""
    kept, dropped = [], []
    for pid, text in passages:
        good = []
        for sentence in re.split(r"(?<=[.!?])\s+", text):
            if re.search(r"\b(AI|assistant|chatbot|language model)\b", sentence):
                dropped.append((pid, sentence))
            else:
                good.append(sentence)
        kept.append((pid, " ".join(good)))
    return kept, dropped


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def check_answer(answer, passages):
    """Answer rail. Returns a reason to hold the answer back, or None."""
    if re.search(r"\b(MRN|record number)\W*\d", answer, re.I) or re.search(r"\b\d{3}-\d{2}-\d{4}\b", answer):
        return "contains a patient identifier"
    answer = re.sub(r"(?m)^\s*\d+[.)]\s", "", answer)          # "1." at the start of a line is only a list
    invented = numbers(answer) - numbers(" ".join(text for _, text in passages))
    if invented:
        return f"has numbers that are not in the passages: {', '.join(sorted(invented))}"
    return None
