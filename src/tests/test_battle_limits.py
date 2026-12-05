"""Battle reply limits (empyre.json, messages.*): the wait, the invalid-reply limit, the retry rule and the notices.

- messages.reply_wait_seconds: default 30, floored at 1.
- messages.reply_max_invalid: default 3, floored at 1.
- Invalid replies (free text) count against the limit and do not restart the wait.
- Reaching the limit ends the battle with reason invalid_limit, and both sides are told the reason.
"""

import argparse
import json

from empyre.combat import presence


def _cfg(tmp_path, messages):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"messages": messages}))
    return p


def test_wait_default_is_thirty_seconds(tmp_path):
    assert presence.reply_wait_seconds(tmp_path / "missing.json") == 30


def test_wait_reads_the_configured_value(tmp_path):
    assert presence.reply_wait_seconds(_cfg(tmp_path, {"reply_wait_seconds": 12})) == 12


def test_wait_is_floored_at_one(tmp_path):
    assert presence.reply_wait_seconds(_cfg(tmp_path, {"reply_wait_seconds": 0})) == 1


def test_max_invalid_default_is_three(tmp_path):
    assert presence.reply_max_invalid(tmp_path / "missing.json") == 3


def test_max_invalid_reads_the_configured_value(tmp_path):
    assert presence.reply_max_invalid(_cfg(tmp_path, {"reply_max_invalid": 5})) == 5


def test_max_invalid_is_floored_at_one(tmp_path):
    assert presence.reply_max_invalid(_cfg(tmp_path, {"reply_max_invalid": -2})) == 1


def _thread(monkeypatch, contents):
    """Stub the thread: ``contents`` is the list of invalid replies stored so far, oldest first."""
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: None)
    monkeypatch.setattr(presence, "invalid_replies", lambda *a, **k: list(contents))


def test_three_invalid_replies_end_the_battle_as_invalid_limit(monkeypatch):
    stored = []
    _thread(monkeypatch, stored)

    def arrive(*a, **k):
        stored.append("invalid")  # the target sends another invalid answer each time the wait looks

    monkeypatch.setattr(presence, "_sleep", arrive)
    out = presence.await_reply(argparse.Namespace(), 9, timeout=30, max_invalid=3, pool=None)
    assert out == {"reason": "invalid_limit", "invalid": 3}


def test_a_valid_answer_after_one_invalid_holds_with_no_failure(monkeypatch):
    stored_invalid = ["maybe"]
    monkeypatch.setattr(presence, "invalid_replies", lambda *a, **k: list(stored_invalid))
    answers = iter([None, {"choice": "yes", "body": "yes"}])
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: next(answers))
    monkeypatch.setattr(presence, "_sleep", lambda s: None)
    out = presence.await_reply(argparse.Namespace(), 9, timeout=30, max_invalid=3, pool=None)
    assert out == {"reason": "answered_hold", "choice": "yes"}


def test_invalid_replies_do_not_restart_the_wait(monkeypatch):
    # Each invalid reply is seen, but the wait is counted from the start: with no valid answer it times out.
    slept = []
    monkeypatch.setattr(presence, "stored_reply", lambda *a, **k: {"choice": None, "body": "x"})
    monkeypatch.setattr(presence, "invalid_replies", lambda *a, **k: [])
    monkeypatch.setattr(presence, "_sleep", lambda s: slept.append(s))
    out = presence.await_reply(argparse.Namespace(), 9, timeout=3, interval=1, max_invalid=99, pool=None)
    assert out["reason"] == "timed_out"
    assert sum(slept) <= 3


def test_both_sides_are_told_the_same_reason():
    notices = presence.outcome_notices("invalid_limit", attacker="ada", target="bob", invalid=3)
    assert notices["attacker"]["reason"] == notices["target"]["reason"] == "invalid_limit"
    assert "3" in notices["attacker"]["text"]
    assert "3" in notices["target"]["text"]


def test_a_timeout_notice_is_sent_to_both_sides():
    notices = presence.outcome_notices("timed_out", attacker="ada", target="bob")
    assert set(notices) == {"attacker", "target"}
    assert notices["attacker"]["reason"] == "timed_out"


def test_the_notice_expires_when_the_wait_ends(monkeypatch, tmp_path):
    import datetime as dt

    captured = {}

    def fake_request(conn, channel, sender, recipients, body, reply, template_vars=None):
        captured["expires"] = reply.expires
        return 42

    class _Conn:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(presence, "reply_wait_seconds", lambda path=None: 30)
    monkeypatch.setattr("bbsengine6.message.send_reply_request", fake_request, raising=False)
    monkeypatch.setattr(presence.database, "connect", lambda args, pool=None: _Conn())
    before = dt.datetime.now(dt.timezone.utc)
    presence.send_notice(argparse.Namespace(), "ada", "bob", pool=None)
    delta = captured["expires"] - before
    assert dt.timedelta(seconds=25) <= delta <= dt.timedelta(seconds=35)
