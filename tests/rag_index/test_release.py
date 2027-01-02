"""The finished tool, end to end. Passes once all five gaps are filled."""
from ragops.index import build, live_build, setup, update_guideline
from ragops.release import check_build, reasons_to_refuse, rollback, switch


def test_good_build_goes_live_and_can_be_undone(db):
    update_guideline(db, "cast_update")
    first, new = live_build(db), build(db, "cast update")
    assert reasons_to_refuse(check_build(db, new)) == []
    switch(db, new, "Joe", "cast update")
    assert rollback(db, "Joe", "test") == first == live_build(db)
    assert db.execute("SELECT status FROM builds WHERE id = %s", (new,)).fetchone()[0] == "bad"


def test_a_different_embedding_version_is_refused(db):
    check = check_build(db, build(db, "new model", embedding="words-v2"))
    assert check["facts_found"] < 0.5
    assert reasons_to_refuse(check)


def test_the_first_index_would_be_refused_today(db):
    assert reasons_to_refuse(check_build(db, live_build(db)))


def test_setup_leaves_other_schemas_alone(db):
    """Tests must never erase the tables the notebook is using."""
    mine = db.execute("SELECT current_schema()").fetchone()[0]
    db.execute(f"CREATE SCHEMA {mine}_other")
    try:
        db.execute(f"SET search_path TO {mine}_other, {mine}, public")
        setup(db)
        assert db.execute(f"SELECT count(*) FROM {mine}.builds").fetchone()[0] == 1
    finally:
        db.execute(f"SET search_path TO {mine}, public")
        db.execute(f"DROP SCHEMA {mine}_other CASCADE")
