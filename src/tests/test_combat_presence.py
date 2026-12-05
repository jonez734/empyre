"""Starting a battle: check bed for whether the target is online, notify them, and wait for a response.

- online(): a member is online when they have an unexpired session in engine.__session.
- notify_target(): when the target is online, send them a message through bbsengine6.message.
- await_response(): wait up to a timeout for the target's reply. No reply means the battle runs as the archive does.
"""

import argparse
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from empyre.combat import presence


def test_an_offline_target_is_not_notified(monkeypatch):
    monkeypatch.setattr(presence, "is_online", lambda *a, **k: False)
    sent = []
    monkeypatch.setattr(presence, "_send", lambda *a, **k: sent.append(1))
    assert presence.notify_target(argparse.Namespace(), "attacker", "defender", pool=None) is False
    assert sent == []


def test_an_online_target_is_sent_a_message(monkeypatch):
    monkeypatch.setattr(presence, "is_online", lambda *a, **k: True)
    sent = []
    monkeypatch.setattr(presence, "_send", lambda args, to, body, **k: sent.append((to, body)) or 42)
    assert presence.notify_target(argparse.Namespace(), "attacker", "defender", pool=None) is True
    assert sent[0][0] == "defender"
    assert "attacker" in sent[0][1]


def test_no_response_within_the_timeout_runs_the_battle(monkeypatch):
    monkeypatch.setattr(presence, "response_received", lambda *a, **k: False)
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    assert presence.await_response(argparse.Namespace(), "message-1", timeout=3, pool=None) is False


def test_a_response_ends_the_wait_early(monkeypatch):
    answers = iter([False, True])
    monkeypatch.setattr(presence, "response_received", lambda *a, **k: next(answers))
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    assert presence.await_response(argparse.Namespace(), "message-1", timeout=3, pool=None) is True


def test_the_wait_is_bounded_in_seconds(monkeypatch):
    calls = []
    monkeypatch.setattr(presence, "response_received", lambda *a, **k: False)
    monkeypatch.setattr(presence, "_sleep", lambda s: calls.append(s))
    presence.await_response(argparse.Namespace(), "message-1", timeout=3, pool=None, interval=1)
    assert sum(calls) <= 3


def test_an_online_target_that_does_not_respond_still_gets_fought(monkeypatch):
    from empyre.combat import attackarmy

    monkeypatch.setattr(presence, "is_online", lambda *a, **k: True)
    monkeypatch.setattr(presence, "_send", lambda *a, **k: 99)
    monkeypatch.setattr(presence, "response_received", lambda *a, **k: False)
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "fight"


def test_an_online_target_that_responds_holds_the_battle(monkeypatch):
    from empyre.combat import attackarmy

    monkeypatch.setattr(presence, "is_online", lambda *a, **k: True)
    monkeypatch.setattr(presence, "_send", lambda *a, **k: 99)
    monkeypatch.setattr(presence, "response_received", lambda *a, **k: True)
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "held"


def test_an_offline_target_is_fought_at_once(monkeypatch):
    from empyre.combat import attackarmy

    monkeypatch.setattr(presence, "is_online", lambda *a, **k: False)
    monkeypatch.setattr(presence, "_send", lambda *a, **k: pytest.fail("must not send"))
    assert attackarmy.pre_battle(argparse.Namespace(), "attacker", "defender", pool=None, timeout=2) == "fight"
