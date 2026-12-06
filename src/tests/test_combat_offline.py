"""Offline attacks: an attack resolves against a target who is not logged in.

- Both player rows are locked (select ... for update) in moniker order, so mutual attacks cannot deadlock.
- A lock that cannot be taken within combat.lock_wait_seconds returns busy and writes nothing; the attacker keeps the turn.
- The outcome does not depend on whether a notice was sent.
- Each record is saved once, and a news entry is written.
"""

import json

import pytest

import contextlib

from empyre.combat import offline


@contextlib.contextmanager
def _fake_conn(args, pool):
    class _Conn:
        def commit(self):
            pass

        def cursor(self):
            return _Cur()

    class _Cur:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def execute(self, *a, **k):
            pass

        def fetchone(self):
            return None

    yield _Conn()


class _StubPlayer:
    """Stands in for a locked Player: a moniker, a soldier count, and an update that records the write."""

    def __init__(self, moniker, soldiers=10):
        self.moniker = moniker
        self.soldiers = soldiers

    def update(self, conn, commit=True):
        return True


@pytest.fixture(autouse=True)
def _no_database(monkeypatch):
    monkeypatch.setattr(offline, "_connection", _fake_conn)


def test_lock_order_is_moniker_order_regardless_of_who_attacks():
    assert offline.lock_order("zed", "ada") == ["ada", "zed"]
    assert offline.lock_order("ada", "zed") == ["ada", "zed"]


def test_the_same_player_is_locked_once():
    assert offline.lock_order("ada", "ada") == ["ada"]


def test_lock_wait_defaults_to_five_seconds(tmp_path):
    assert offline.lock_wait_seconds(tmp_path / "missing.json") == 5


def test_lock_wait_reads_the_configured_value(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {"lock_wait_seconds": 9}}))
    assert offline.lock_wait_seconds(p) == 9


def test_lock_wait_is_floored_at_one(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {"lock_wait_seconds": 0}}))
    assert offline.lock_wait_seconds(p) == 1


def test_a_lock_timeout_returns_busy_and_writes_nothing(monkeypatch):
    class LockTimeout(Exception):
        pass

    writes = []
    monkeypatch.setattr(offline, "_lock_and_load", lambda *a, **k: (_ for _ in ()).throw(offline.LockBusy()))
    monkeypatch.setattr(offline, "_write_outcome", lambda *a, **k: writes.append(1))
    out = offline.attack_offline(None, "ada", "zed", pool=None)
    assert out == {"result": "busy", "turn_spent": False}
    assert writes == []


def test_a_resolved_attack_writes_both_rows_and_one_news_entry(monkeypatch):
    calls = {"write": 0, "news": 0}
    monkeypatch.setattr(offline, "_lock_and_load", lambda *a, **k: (_StubPlayer("ada"), _StubPlayer("zed")))
    monkeypatch.setattr(offline, "_resolve", lambda a, t: {"winner": "attacker", "land_taken": 3, "summary": "won"})

    def write(args, a, t, result, conn=None):
        calls["write"] += 1
        calls["news"] += 1

    monkeypatch.setattr(offline, "_write_outcome", write)
    out = offline.attack_offline(None, "ada", "zed", pool=None)
    assert out["result"] == "attacker"
    assert calls == {"write": 1, "news": 1}


def test_a_notice_does_not_change_the_outcome(monkeypatch):
    monkeypatch.setattr(offline, "_lock_and_load", lambda *a, **k: (_StubPlayer("ada"), _StubPlayer("zed")))
    monkeypatch.setattr(offline, "_resolve", lambda a, t: {"winner": "attacker", "land_taken": 3, "summary": "won"})
    monkeypatch.setattr(offline, "_write_outcome", lambda *a, **k: None)
    with_notice = offline.attack_offline(None, "ada", "zed", pool=None, notified=True)
    without = offline.attack_offline(None, "ada", "zed", pool=None, notified=False)
    assert with_notice["result"] == without["result"]


def test_both_player_records_are_written_through_update_on_the_locked_connection(monkeypatch):
    """The outcome changes the stats: each locked player is rebuilt and written with Player.update on the same
    connection, with commit left to the attack's transaction."""
    written = []

    class FakePlayer:
        def __init__(self, moniker):
            self.moniker = moniker

        def update(self, conn, commit=True):
            written.append((self.moniker, commit, conn))
            return True

    monkeypatch.setattr(offline, "_lock_and_load", lambda *a, **k: (FakePlayer("ada"), FakePlayer("zed")))
    monkeypatch.setattr(offline, "_resolve", lambda a, t: {"winner": "attacker", "land_taken": 0, "summary": "won"})
    monkeypatch.setattr(offline, "_write_outcome", lambda *a, **k: None)
    offline.attack_offline(None, "ada", "zed", pool=None)
    assert [w[0] for w in written] == ["ada", "zed"]
    assert all(w[1] is False for w in written)
    assert len({id(w[2]) for w in written}) == 1
