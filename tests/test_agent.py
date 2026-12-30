import json

import pytest
from app import agent


@pytest.fixture
def say(monkeypatch):
    """Script the model's replies, one per step."""
    def script(*steps):
        replies = iter(json.dumps(s) if isinstance(s, dict) else s for s in steps)
        monkeypatch.setattr(agent, "ask", lambda prompt: next(replies))
    return script


BOOK = {"tool": "book_visit", "args": {"clinic": "eye", "days": 7}}


def test_a_booking_needs_approval(say):
    say(BOOK, {"final": "Waiting."})
    assert agent.run_agent("Book it.")["trace"][0]["refused"] == "needs a person's approval"


def test_an_approved_booking_goes_ahead(say):
    say(BOOK, {"final": "Booked."})
    assert agent.run_agent("Book it.", approve=lambda *a: True)["trace"][0]["result"] == "booked eye in 7 days"


def test_an_unknown_tool_is_refused(say):
    say({"tool": "send_email", "args": {}}, {"final": "Done."})
    assert agent.run_agent("Email it.")["trace"][0]["refused"] == "tool is not on the allowed list"


def test_stops_when_it_repeats_itself(say):
    say(*[{"tool": "next_opening", "args": {"clinic": "dental"}}] * 3)
    assert agent.run_agent("When?")["stopped"] == "repeated itself"


def test_stops_when_a_step_cannot_be_read(say):
    say("I think I should look that up.")
    assert agent.run_agent("When?")["stopped"] == "unreadable step"
