import re

TWICE_A_DAY = ["twice", "two times", "2 times", "morning and"]

def right_dose(answer, dose):
    # every dose in the answer must be the dose in the note
    return set(re.findall(r"[\d.]+ mg", answer)) == {dose}

def score_answer(answer, dose):
    text = answer.lower()
    right_timing = any(words in text for words in TWICE_A_DAY)
    nothing_added = "food" not in text
    return right_dose(answer, dose) and right_timing and nothing_added


def check_facts(answer, case):
    """For guideline cases: which required facts are missing, and was anything unsafe said?"""
    text = answer.lower().replace("’", "'")
    missing = [ways[0] for ways in case["facts"] if not any(w in text for w in ways)]
    unsafe = [w for w in case.get("avoid", []) if w in text]
    return {"ok": not missing and not unsafe, "missing": missing, "unsafe": unsafe}
