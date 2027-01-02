"""Gap 11a: only current, unexpired guidelines go into a new index."""
from ragops.index import build


def versions(db):
    build_id = build(db, "test")
    rows = db.execute("SELECT doc_id, version FROM passages WHERE build_id = %s", (build_id,))
    return {f"{doc_id} v{version}" for doc_id, version in rows}


def test_approved_guidelines_are_included(db):
    assert {"p-01 v2", "p-12 v2", "p-16 v2"} <= versions(db)


def test_superseded_guidelines_are_left_out(db):
    assert "p-12 v1" not in versions(db), "the old 4,000 mg warfarin rule is in the index"


def test_drafts_are_left_out(db):
    assert "p-16 v3" not in versions(db)


def test_expired_guidelines_are_left_out(db):
    assert "p-30 v1" not in versions(db)


def test_a_draft_with_a_future_end_date_is_still_left_out(db):
    db.execute("UPDATE guidelines SET expires_on = '2999-01-01' WHERE doc_id = 'p-16' AND version = 3")
    assert "p-16 v3" not in versions(db), "check the brackets around your OR"


def test_a_current_guideline_with_a_future_end_date_is_included(db):
    db.execute("UPDATE guidelines SET expires_on = '2999-01-01' WHERE doc_id = 'p-30'")
    assert "p-30 v1" in versions(db)
