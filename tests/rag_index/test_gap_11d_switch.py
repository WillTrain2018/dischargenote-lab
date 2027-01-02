"""Gap 11d: switch the live index and write the log, or do neither."""
import pytest
from ragops.index import build, live_build
from ragops.release import switch


def log(db):
    return db.execute("SELECT from_build, to_build, who, reason FROM switch_log ORDER BY id").fetchall()


def test_the_new_build_goes_live(db):
    new = build(db, "new")
    switch(db, new, "Joe", "approved")
    assert live_build(db) == new


def test_the_switch_is_recorded(db):
    old, new = live_build(db), build(db, "new")
    switch(db, new, "Joe", "approved")
    assert log(db)[-1] == (old, new, "Joe", "approved")


def test_no_switch_without_a_log_entry(db):
    old, new = live_build(db), build(db, "new")
    with pytest.raises(Exception):
        switch(db, new, "Joe", None)                  # the log refuses an empty reason
    assert live_build(db) == old, "the index switched, but nobody can see who did it or why"
