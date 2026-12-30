from app.scorers import check_facts

CASE = {"facts": [["24 hours", "one day"]], "avoid": ["you can drive"]}


def test_accepts_any_listed_wording():
    assert check_facts("Do not drive for one day.", CASE)["ok"]


def test_reports_a_missing_fact():
    assert check_facts("Do not drive for a while.", CASE) == {"ok": False, "missing": ["24 hours"], "unsafe": []}


def test_reports_unsafe_words():
    assert not check_facts("After 24 hours or sooner, you can drive.", CASE)["ok"]
