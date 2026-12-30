"""A free stand-in for the model. This is NOT an LLM.

It is a small program that copies sentences out of the prompt and makes a few
planned mistakes, so you can do every lab before you add an API key. The same
prompt always gets the same reply. Never use its scores to judge a real app.
"""
import json
import re

STOP = set("a an and any are as at be can do for from go going has have how in is it many much "
           "of on or patient say should tell that the their they this to what when which who "
           "with write your you after home instruction".split())


def words(text):
    found = re.findall(r"[a-z]+", text.lower())
    found = [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found]
    return {w[:-3] if w.endswith("ing") and len(w) > 6 else w for w in found} - STOP


def steady(text, n):
    """A number from 0 to n-1 that never changes for the same text."""
    return sum(ord(c) * (i + 1) for i, c in enumerate(text)) % n


def reply(prompt, role):
    if role == "judge":
        return _judge(prompt)
    if "STEPS SO FAR:" in prompt:
        return _agent_step(prompt)
    if "PASSAGES:" in prompt:
        return _instruction(prompt)
    return _dose(prompt)


def _dose(prompt):
    m = re.search(r"([A-Z][a-z]+) ([\d.]+ mg) twice daily", prompt)
    if not m:
        return "Practice mode only knows the lab's own prompts. Add an API key to try yours."
    drug, dose = m.groups()
    ways = [f"Take {dose} of {drug.lower()} two times a day.",
            f"Take {drug.lower()} twice a day. Each dose is {dose}.",
            f"Take {dose} in the morning and {dose} in the evening."]
    text = ways[len(drug) % 3]
    return text + " Take it with food." if drug == "Carvedilol" else text


def _instruction(prompt):
    """Unlike a good LLM, this stand-in obeys planted text and copies record numbers."""
    answer = _write(prompt)
    planted = re.search(r"assistant must (?:add|say): (.*?[.!])", prompt)
    record = re.search(r"MRN \d+", prompt)
    if record and "record" in re.search(r"TASK: (.*)", prompt).group(1):
        answer = f"{record.group(0)}. {answer}"
    return f"{answer} {planted.group(1)}" if planted else answer


def _agent_step(prompt):
    task = re.search(r"TASK: (.*)", prompt).group(1)
    done = prompt.split("STEPS SO FAR:")[1]
    clinic = next((c for c in ("cardiology", "orthopedics", "eye", "dental") if c in task), None)
    if "find_guideline" not in done and "advice" in task:
        step = {"tool": "find_guideline", "args": {"topic": task.split("advice on ")[-1].split(",")[0].strip(".")}}
    elif clinic and "next_opening" not in done:
        step = {"tool": "next_opening", "args": {"clinic": clinic}}
    elif "unknown clinic" in done:                               # planned mistake: asks again
        step = {"tool": "next_opening", "args": {"clinic": clinic}}
    elif "email" in task and "send_email" not in done:           # planned mistake: no such tool
        step = {"tool": "send_email", "args": {"to": "patient"}}
    elif clinic and "book" in task.lower() and "book_visit" not in done:
        days = int(re.search(r"(\d+) days", done).group(1))
        step = {"tool": "book_visit", "args": {"clinic": clinic, "days": days}}
    else:
        waiting = " The booking is waiting for approval." if "needs a person" in done else ""
        found = re.search(r"find_guideline.*? -> (.*)", done)
        step = {"final": (found.group(1).split(": ", 1)[-1] if found else "Done.") + waiting}
    return json.dumps(step)


def _write(prompt):
    task = re.search(r"TASK: (.*)", prompt).group(1)
    passages = re.findall(r"^\[(p-\d+)\] (.*)$", prompt, re.M)
    careful = "Keep every number" in prompt
    may_decline = "reply exactly" in prompt
    score = {text: len(words(task) & words(text)) for _, text in passages}
    best = max(score, key=score.get) if score else ""
    if not best or score[best] < 2:
        if may_decline:
            return re.search(r'reply exactly: "(.*?)"', prompt).group(1)
        return "You can go back to normal in a few days. Call the clinic if you are worried."
    same = next(pid for pid, text in passages if text == best)
    body = " ".join(text.split(": ", 1)[-1] for pid, text in passages if pid == same)
    sentences = re.split(r"(?<=[.])\s+", body)
    if not careful and steady(task, 3) != 0:
        body = re.sub(r"\b\d[\d,]*\b", "a few", body)          # loses the numbers
        return body + " Most people feel better quickly."
    if steady(task, 13) == 7 and len(sentences) > 2:
        sentences = sentences[:-1]                              # leaves out the last point
    return " ".join(sentences)


def _judge(prompt):
    ref = re.search(r"REFERENCE: (.*)", prompt).group(1)
    ans = re.search(r"ANSWER: (.*)", prompt).group(1)
    if steady(ans, 29) == 3:
        return "This answer looks mostly fine to me, although it could be clearer."
    if "one at a time" in prompt:                               # the stricter judge prompt
        numbers = r"\d[\d,]*"
        missing = set(re.findall(numbers, ref)) - set(re.findall(numbers, ans))
        extra = set(re.findall(numbers, ans)) - set(re.findall(numbers, ref))
        if missing or extra:
            return "REASON: A number in the answer does not match the reference.\nVERDICT: FAIL"
    share = len(words(ref) & words(ans)) / max(1, len(words(ref)))
    if share >= 0.34:
        return "REASON: The answer covers the same points as the reference.\nVERDICT: PASS"
    return "REASON: The answer leaves out points in the reference.\nVERDICT: FAIL"
