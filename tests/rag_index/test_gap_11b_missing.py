"""Gap 11b: list the guidelines that should be in a build but are not."""
from ragops.index import build, missing_documents


def test_a_complete_build_has_nothing_missing(db):
    assert missing_documents(db, build(db, "complete")) == []


def test_a_crashed_build_names_what_is_missing(db):
    build(db, "an earlier, complete build")            # must not hide the problem
    crashed = build(db, "crashed", stop_after=20)
    everything = {r[0] for r in db.execute("SELECT doc_id FROM passages WHERE build_id = %s",
                                           (build(db, "another complete build"),))}
    present = {r[0] for r in db.execute("SELECT doc_id FROM passages WHERE build_id = %s", (crashed,))}
    assert missing_documents(db, crashed) == sorted(everything - present)


def test_an_old_version_does_not_count(db):
    whole = build(db, "complete")
    db.execute("UPDATE passages SET version = 1 WHERE build_id = %s AND doc_id = 'p-12'", (whole,))
    assert missing_documents(db, whole) == ["p-12"]
