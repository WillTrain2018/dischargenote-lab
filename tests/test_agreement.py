from pytest import approx
from evals.agreement import compare


def test_kappa_worked_by_hand():
    human = [True] * 5 + [False] * 5
    grader = [True] * 5 + [True, True] + [False] * 3
    r = compare(human, grader)
    # agree on 8 of 10; chance is 0.5 x 0.7 + 0.5 x 0.3 = 0.5
    assert r["agreement"] == 0.8
    assert r["kappa"] == approx(0.6)
    assert (r["false_pass"], r["false_fail"]) == (2, 0)
