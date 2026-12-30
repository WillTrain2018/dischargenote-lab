import pytest
from app.scorers import score_answer

@pytest.mark.parametrize("answer, expected", [
    ("Take 25 mg two times a day.", True),          # new wording, same meaning
    ("Take 2.5 mg twice daily.", False),            # wrong dose
    ("Take 25 mg twice a day with food.", False),   # added advice
])
def test_score_answer(answer, expected):
    assert score_answer(answer, "25 mg") == expected
