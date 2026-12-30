"""Checks app/model.py with a fake client, so no key or money is needed."""
from types import SimpleNamespace as Fake

import pytest
from app import model


@pytest.fixture
def client(monkeypatch, tmp_path):
    sent = []

    def create(**request):
        sent.append(request)
        return Fake(content=[Fake(type="thinking", thinking="hmm"), Fake(type="text", text=" Take 25 mg. ")],
                    usage=Fake(input_tokens=1000, output_tokens=100), stop_reason="end_turn")

    monkeypatch.setenv("LAB_MODE", "live")
    monkeypatch.setattr(model, "CACHE", tmp_path)
    monkeypatch.setattr(model, "calls", [])
    monkeypatch.setattr(model, "_client", lambda: Fake(messages=Fake(create=create)))
    return sent


def test_keeps_only_the_text(client):
    assert model.ask("hello") == "Take 25 mg."


def test_a_repeat_is_free(client):
    model.ask("hello")
    first = model.spent()
    model.ask("hello")
    assert len(client) == 1 and model.spent() == first > 0


def test_stops_at_the_spending_limit(client, monkeypatch):
    monkeypatch.setitem(model.SETTINGS["limits"], "spend_usd", 0)
    with pytest.raises(model.SpendLimit):
        model.ask("hello")
    assert client == []
