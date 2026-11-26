"""AuthService login goes through EmpyrePlayerService, which talks to bed through an injected client (the seam).

Login is fail closed: bed decides the credentials and the envelope. Empyre relays bed's reply shape
(``auth_result`` on success, ``error`` with ``code``/``recoverable`` on failure). When bed is unreachable empyre
answers ``bed_unavailable`` (recoverable) and never checks a local password.

The seam is ``EmpyrePlayerService(args, bed=...)``: a fake bed client returns canned bed replies, so these tests
exercise the envelope contract without a socket or a database.
"""

import argparse
import asyncio
from unittest.mock import MagicMock, patch

from bed.client import BedUnavailable
from empyre.api.handler import AuthService, SessionManager
from empyre.services import EmpyrePlayerService


class FakeBed:
    """Stands in for bed's login. ``reply`` is returned from ``auth``; ``raises`` is raised instead."""

    def __init__(self, reply=None, raises=None):
        self.reply = reply
        self.raises = raises
        self.calls = []

    async def auth(self, moniker, password):
        self.calls.append((moniker, password))
        if self.raises is not None:
            raise self.raises
        return self.reply


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _args():
    return argparse.Namespace(databasename="zoid6test", databasehost="127.0.0.1", bed_disable=False)


def _auth_with(bed):
    """An AuthService whose login uses the given fake bed client."""
    service = EmpyrePlayerService(_args(), bed=bed)
    return AuthService(_args(), SessionManager(), player_service=service)


def _success_reply(**extra):
    reply = {
        "type": "auth_result",
        "success": True,
        "moniker": "alice",
        "is_sysop": False,
        "owns_tables": False,
        "session_id": "s-1",
        "token": "tok-1",
        "expires_at": "2026-06-25T11:32:00Z",
        "balance": 42,
    }
    reply.update(extra)
    return reply


def _login(auth, message):
    """Run login with post-login side effects stubbed, so only the envelope is under test."""
    with patch("bbsengine6.message.deliver_pending_on_connect", return_value=[]), \
            patch("bbsengine6.message.get_unread_count", return_value=0):
        return _run(auth._handle_auth(MagicMock(), message))


def test_success_relays_bed_token_session_and_expiry():
    bed = FakeBed(reply=_success_reply())
    result = _login(_auth_with(bed), {"moniker": "alice", "password": "pw"})
    assert result["type"] == "auth_result"
    assert result["success"] is True
    assert result["moniker"] == "alice"
    assert result["token"] == "tok-1"
    assert result["session_id"] == "s-1"
    assert result["expires_at"] == "2026-06-25T11:32:00Z"
    assert result["owns_tables"] is False
    assert result["is_sysop"] is False
    assert result["balance"] == 42
    assert bed.calls == [("alice", "pw")]


def test_success_without_balance_still_logs_in_and_omits_it():
    reply = _success_reply()
    del reply["balance"]
    result = _login(_auth_with(FakeBed(reply=reply)), {"moniker": "alice", "password": "pw"})
    assert result["success"] is True
    assert result["token"] == "tok-1"
    assert "balance" not in result


def test_bed_bad_credentials_is_relayed_as_a_hard_error():
    bed = FakeBed(reply={"type": "error", "code": "bad_credentials", "message": "bad", "recoverable": False})
    result = _login(_auth_with(bed), {"moniker": "alice", "password": "wrong"})
    assert result["type"] == "error"
    assert result["code"] == "bad_credentials"
    assert result["recoverable"] is False


def test_bed_database_error_is_relayed_as_a_hard_error():
    bed = FakeBed(reply={"type": "error", "code": "database_error", "message": "db", "recoverable": False})
    result = _login(_auth_with(bed), {"moniker": "alice", "password": "pw"})
    assert result["code"] == "database_error"
    assert result["recoverable"] is False


def test_empty_input_is_refused_without_calling_bed():
    bed = FakeBed(reply=_success_reply())
    result = _login(_auth_with(bed), {"moniker": "", "password": ""})
    assert result["type"] == "error"
    assert result["code"] == "missing_credentials"
    assert result["recoverable"] is False
    assert bed.calls == []


def test_bed_unreachable_is_fail_closed_and_recoverable():
    bed = FakeBed(raises=BedUnavailable("connection refused"))
    with patch("empyre.services.player.EmpyrePlayerService._check_password_local") as local_check:
        result = _login(_auth_with(bed), {"moniker": "alice", "password": "pw"})
    assert result["type"] == "error"
    assert result["code"] == "bed_unavailable"
    assert result["recoverable"] is True
    local_check.assert_not_called()


def test_login_sends_bed_the_auth_message_not_player_auth():
    # bed's login is the ``auth`` message; no server handles ``player_auth``.
    from empyre.services.player import _BedPlayerClient

    sent = []

    class Conn:
        async def send(self, message):
            sent.append(message)
            return _success_reply()

    client = _BedPlayerClient.__new__(_BedPlayerClient)
    client._conn = Conn()
    _run(client.auth("alice", "pw"))
    assert sent == [{"type": "auth", "moniker": "alice", "password": "pw"}]
