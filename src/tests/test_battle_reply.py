"""Battle notices take a stored yes/no reply (see handbook/todo/message-reply-wiring.md).

- A notice is a flagged message with options yes (hold) and no (fight now), sent to one target.
- Only a stored reply counts. A read is not a response.
- Offline targets are fought at once, with nothing sent.
"""

import argparse
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from empyre.combat import presence

ARGS = argparse.Namespace(debug=False)


def test_the_notice_options_are_yes_and_no():
    opts = presence.NOTICE_OPTIONS
    assert [o[0] for o in opts] == ["yes", "no"]


def test_yes_holds_the_battle():
    assert presence.outcome_for_choice("yes") == "held"


def test_no_fights_now():
    assert presence.outcome_for_choice("no") == "fight"


def test_free_text_is_not_a_valid_answer():
    assert presence.outcome_for_choice(None) is None


def test_a_read_without_a_reply_does_not_hold(monkeypatch):
    # The reply lookup is the only signal: a read on the notice is not a response.
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: None)
    monkeypatch.setattr(presence, "invalid_replies", lambda *a, **k: [])
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    assert presence.await_reply(ARGS, 7, timeout=2, pool=None) == {"reason": "timed_out"}


def test_a_stored_yes_holds(monkeypatch):
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: {"choice": "yes", "body": "yes"})
    assert presence.await_reply(ARGS, 7, timeout=2, pool=None) == {"reason": "answered_hold", "choice": "yes"}


def test_a_stored_no_fights_now(monkeypatch):
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: {"choice": "no", "body": "no"})
    assert presence.await_reply(ARGS, 7, timeout=2, pool=None) == {"reason": "answered_fight", "choice": "no"}


def test_an_offline_target_is_fought_at_once_and_nothing_is_sent(monkeypatch):
    monkeypatch.setattr(presence, "is_online", lambda *a, **k: False)
    monkeypatch.setattr(presence, "send_notice", lambda *a, **k: pytest.fail("must not send"))
    assert presence.start_battle(ARGS, "ada", "bob", pool=None) == {"reason": "offline"}


def test_an_online_target_gets_a_flagged_notice(monkeypatch):
    sent = {}
    monkeypatch.setattr(presence, "is_online", lambda *a, **k: True)
    monkeypatch.setattr(presence, "send_notice", lambda args, a, t, **k: sent.update(a=a, t=t) or 11)
    monkeypatch.setattr(presence, "await_reply", lambda *a, **k: {"reason": "timed_out"})
    presence.start_battle(ARGS, "ada", "bob", pool=None)
    assert sent == {"a": "ada", "t": "bob"}


def test_a_valid_answer_needs_no_follow_up():
    assert presence.on_battle_reply(ARGS, {"id": 1}, "bob", "yes", "yes") is None
    assert presence.on_battle_reply(ARGS, {"id": 1}, "bob", "no", "no") is None


def test_free_text_asks_the_target_to_answer_yes_or_no():
    follow = presence.on_battle_reply(ARGS, {"id": 1}, "bob", None, "maybe later")
    assert follow["template"] == "Please answer yes or no."
    assert follow["recipient"] == "bob"


def test_the_handler_is_registered_under_its_name():
    from bbsengine6.message import get_reply_handler

    presence.register_handlers()
    assert get_reply_handler(presence.HANDLER_NAME) is presence.on_battle_reply


def test_an_ambiguous_or_unknown_answer_gets_the_follow_up():
    for reason in ("no_match", "ambiguous"):
        follow = presence.on_battle_reply(ARGS, {"id": 1}, "bob", None, "re", reason)
        assert follow is not None and follow["recipient"] == "bob"


def test_a_prefix_answer_is_a_valid_choice():
    assert presence.on_battle_reply(ARGS, {"id": 1}, "bob", "yes", "ye", "matched") is None
