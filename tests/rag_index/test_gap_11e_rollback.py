"""Gap 11e: find the right build to go back to."""
import pytest
from ragops.index import build, live_build
from ragops.release import last_good_build, rollback


def go_live(db, build_id):
    """Switches directly, so these tests don't depend on gap 11d."""
    db.execute("INSERT INTO switch_log (from_build, to_build, who, reason) VALUES (%s, %s, 'test', 'test')",
               (live_build(db), build_id))
    db.execute("UPDATE live_index SET build_id = %s", (build_id,))


def test_goes_back_one_build(db):
    first, second = live_build(db), build(db, "second")
    go_live(db, second)
    assert last_good_build(db) == first


def test_skips_a_build_marked_bad(db):
    first, second, third = live_build(db), build(db, "second"), build(db, "third")
    go_live(db, second)
    go_live(db, third)
    db.execute("UPDATE builds SET status = 'bad' WHERE id = %s", (second,))
    assert last_good_build(db) == first


def test_never_goes_back_to_the_bad_build(db):
    first, second = live_build(db), build(db, "second")
    go_live(db, second)
    db.execute("UPDATE builds SET status = 'bad' WHERE id = %s", (second,))
    go_live(db, first)                                # this is what a rollback does
    assert last_good_build(db) is None, f"a second rollback would bring back build {second}"


def test_nothing_to_go_back_to(db):
    assert last_good_build(db) is None
    with pytest.raises(RuntimeError):
        rollback(db, "Joe", "no reason")
