"""Gap 11c: the rule for refusing a build. No database needed."""
import pytest
from ragops.release import reasons_to_refuse

GOOD = {"build": 2, "finished": True, "marked_bad": False, "embedding": "words-v1", "app_embedding": "words-v1",
        "missing": [], "out_of_date": [], "facts_found": 1.0, "critical_lost": []}


def test_a_good_build_is_allowed():
    assert reasons_to_refuse(GOOD, lowest=0.9) == []


@pytest.mark.parametrize("problem", [
    {"finished": False},
    {"marked_bad": True},
    {"embedding": "words-v2"},
    {"missing": ["p-12"]},
    {"out_of_date": ["p-12 v1"]},
    {"critical_lost": ["gl-12"], "facts_found": 0.95},        # the average still looks fine
    {"facts_found": 0.85},
])
def test_each_problem_alone_is_enough(problem):
    assert reasons_to_refuse({**GOOD, **problem}, lowest=0.9), f"this build was allowed: {problem}"


def test_exactly_on_the_limit_is_allowed():
    assert reasons_to_refuse({**GOOD, "facts_found": 0.9}, lowest=0.9) == []


def test_every_reason_is_listed():
    assert len(reasons_to_refuse({**GOOD, "finished": False, "missing": ["p-12"]}, lowest=0.9)) == 2
