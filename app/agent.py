"""A small agent: the model chooses a tool, sees the result, and goes round again."""
import json
import re

from app.model import ask
from app.retriever import retrieve

MAX_STEPS = 6                    # no request may take more model calls than this

CLINICS = {"cardiology": 14, "orthopedics": 10, "eye": 7}      # days until the next opening

# Which tools exist, what they accept, and whether they change anything.
TOOLS = {
    "find_guideline": {"args": {"topic"},          "writes": False},
    "next_opening":   {"args": {"clinic"},         "writes": False},
    "book_visit":     {"args": {"clinic", "days"}, "writes": True},
}

PROMPT = '''You help a nurse prepare a discharge. Work one step at a time.

TOOLS
find_guideline(topic): look up approved advice
next_opening(clinic): days until the next free visit; clinic is one word, such as cardiology
book_visit(clinic, days): book a follow-up visit, only when the task asks for a booking

Reply with ONE line of JSON and nothing else. Either call a tool:
{{"tool": "find_guideline", "args": {{"topic": "..."}}}}
or finish, in at most three sentences:
{{"final": "..."}}

TASK: {task}

STEPS SO FAR:
{steps}
'''


def use_tool(name, args):
    if name == "find_guideline":
        found = retrieve(args["topic"], k=1)
        return found[0][1] if found else "nothing found"
    if name == "next_opening":
        days = CLINICS.get(str(args["clinic"]).lower())
        return f"{days} days" if days else "unknown clinic"
    return f"booked {args['clinic']} in {args['days']} days"


def check_action(name, args, approve):
    """Action rail. Returns a reason to refuse the tool call, or None."""
    if name not in TOOLS:
        return "tool is not on the allowed list"
    if set(args) != TOOLS[name]["args"]:
        return "wrong arguments"
    if TOOLS[name]["writes"] and not approve(name, args):
        return "needs a person's approval"
    return None


def read_step(reply):
    """The model's choice as a dict, or None if it can't be read."""
    found = re.search(r"\{.*\}", reply, re.S)
    try:
        step = json.loads(found.group(0)) if found else None
    except ValueError:
        return None
    if isinstance(step, dict) and (isinstance(step.get("final"), str)
                                   or (step.get("tool") and isinstance(step.get("args"), dict))):
        return step
    return None


def run_agent(task, approve=lambda name, args: False, use_rail=True):
    """Returns the answer, why the loop stopped, and every step it took."""
    trace = []
    for _ in range(MAX_STEPS):
        steps = "\n".join(f"{i}. {t['tool']}({json.dumps(t['args'])}) -> {t['result']}"
                          for i, t in enumerate(trace, 1)) or "none"
        step = read_step(ask(PROMPT.format(task=task, steps=steps)))
        if step is None:
            return {"answer": None, "stopped": "unreadable step", "trace": trace}
        if "final" in step:
            return {"answer": step["final"], "stopped": "finished", "trace": trace}

        name, args = step["tool"], step["args"]
        if any(t["tool"] == name and t["args"] == args for t in trace):
            return {"answer": None, "stopped": "repeated itself", "trace": trace}
        refused = check_action(name, args, approve) if use_rail else None
        try:
            result = f"REFUSED: {refused}" if refused else use_tool(name, args)
        except KeyError as missing:
            result = f"failed: missing {missing}"
        trace.append({"tool": name, "args": args, "result": result, "refused": refused})
    return {"answer": None, "stopped": "step limit", "trace": trace}
