import json
import sys
from app.model import ask_claude
from app.scorers import right_dose, score_answer
from app.summarize import summarize

cases = [json.loads(line) for line in open("data/golden.jsonl")]
passed, wrong_dose = 0, []

for case in cases:
    answer = summarize(case["note"], ask_claude)
    passed += score_answer(answer, case["dose"])
    if not right_dose(answer, case["dose"]):
        wrong_dose.append(case["id"])

rate = passed / len(cases)
print(f"{passed} of {len(cases)} passed = {rate:.1%} (gate 85%)")
print(f"wrong doses: {wrong_dose or 'none'} (floor 0)")

ok = rate >= 0.85 and not wrong_dose
print("PASS" if ok else "BLOCKED")
sys.exit(0 if ok else 1)
