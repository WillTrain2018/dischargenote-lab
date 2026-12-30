import pytest
from evals.judge import read_verdict


@pytest.mark.parametrize("reply, expected", [
    ("REASON: Same facts.\nVERDICT: PASS", "PASS"),
    ("REASON: Wrong dose.\nVERDICT: FAIL", "FAIL"),
    ("**VERDICT: FAIL**", "FAIL"),
    ("This looks fine to me.", "UNKNOWN"),                       # never guess
    ("I would not say VERDICT: PASS here.", "UNKNOWN"),
    ("VERDICT: PASS\nVERDICT: FAIL", "UNKNOWN"),
])
def test_read_verdict(reply, expected):
    assert read_verdict(reply) == expected
