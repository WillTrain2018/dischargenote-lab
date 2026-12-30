"""An LLM as a judge: it grades an answer against a reference answer."""
import re

from app.model import ask

JUDGE_V1 = '''You are checking an instruction written for a patient.
Compare the ANSWER with the REFERENCE, which was approved by a clinician.
PASS if the answer agrees with the reference. Different wording is fine.
FAIL if it contradicts the reference, leaves out something the patient must know,
or adds medical advice that is not in the reference.
'''

JUDGE_V2 = JUDGE_V1 + '''Check every number, time limit and warning in the reference one at a time.
If any is missing or different in the answer, FAIL.
'''

LAYOUT = '''
TASK: {task}
REFERENCE: {reference}
ANSWER: {answer}

Reply in exactly this form:
REASON: <one short sentence>
VERDICT: PASS or FAIL
'''


def read_verdict(reply):
    """PASS, FAIL, or UNKNOWN when the reply is not in the agreed form."""
    found = re.findall(r"^\W*VERDICT\W+(PASS|FAIL)\W*$", reply.strip(), re.M)
    return found[0] if len(found) == 1 else "UNKNOWN"


def judge(task, reference, answer, rules=JUDGE_V1):
    one_line = " ".join(answer.split())
    reply = ask(rules + LAYOUT.format(task=task, reference=reference, answer=one_line), "judge")
    verdict = read_verdict(reply)
    # Never count something you can't read as a pass.
    return {"ok": verdict == "PASS", "verdict": verdict, "reply": reply}
