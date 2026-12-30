from evals.gate import decide

LIMITS = {"min_pass_rate": 0.85, "max_drop": 0.05}


def run(failed=(), critical=()):
    return [{"id": f"c{i}", "ok": i not in failed, "critical": i in critical} for i in range(20)]


def test_same_result_is_released():
    assert decide(run(), run(), LIMITS)[0]


def test_one_new_failure_is_allowed():
    released, _, newly = decide(run(), run(failed=[3]), LIMITS)
    assert released and newly == ["c3"]


def test_two_new_failures_are_blocked():
    assert not decide(run(), run(failed=[3, 4]), LIMITS)[0]


def test_one_critical_failure_is_blocked():
    assert not decide(run(), run(failed=[3], critical=[3]), LIMITS)[0]


def test_different_cases_cannot_be_compared():
    assert not decide(run(), run()[:10], LIMITS)[0]


def test_new_cases_can_be_added():
    more = run() + [{"id": "new", "ok": True, "critical": True}]
    assert decide(run(), more, LIMITS)[0]


def test_a_new_critical_case_can_block():
    more = run() + [{"id": "new", "ok": False, "critical": True}]
    assert not decide(run(), more, LIMITS)[0]
