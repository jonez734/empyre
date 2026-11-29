"""empyre checks the stored session token with bed before it asks for a password.

authenticate() first reads this terminal's stored (moniker, token) from bed, then asks bed whether the token is still
good (reconnect). A good token signs in with no prompt. A token error (expired, revoked, invalid, another bed instance,
or garbled) falls through to the password prompt. bed being unreachable stops the sign-in: it does not prompt.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre import auth
from empyre import player as libplayer  # noqa: F401  (imported so the member module resolves)


def _args():
    return argparse.Namespace(debug=False, bed_host="localhost", bed_port=8765, bed_path="/",
                              bed_call_timeout=5.0, bed_probe_timeout=0.25)


@pytest.fixture
def stored(monkeypatch):
    """A stored session for 'jam' with token 'tok-old'.

    Patches bed's own functions on the real bed.tools.authenticate module. Patching sys.modules instead depends on
    import order: an earlier test can leave the real module cached, and the stub is then never seen.
    """
    import bed.tools.authenticate as bed_authenticate

    fake = MagicMock()
    fake.return_value = ("jam", "tok-old")
    monkeypatch.setattr(bed_authenticate, "stored_session_token", MagicMock(return_value=("jam", "tok-old")))
    monkeypatch.setattr(bed_authenticate, "token_directory", MagicMock(return_value="/run/user/1000"))
    return bed_authenticate


def _reconnect(reply):
    svc = MagicMock()

    async def _r(token):
        return reply

    svc.reconnect.side_effect = _r
    return svc


def test_a_good_stored_token_signs_in_without_prompting(stored):
    reply = {"ok": True, "moniker": "jam", "token": "tok-old"}
    with patch.object(auth, "_wire_reconnect_client", return_value=_reconnect(reply)), \
         patch.object(auth, "_bed_authenticate") as prompt, \
         patch.object(auth.member_lib, "set_current_moniker") as set_member:
        moniker = auth.authenticate(_args())
    assert moniker == "jam"
    prompt.assert_not_called()
    set_member.assert_called_once_with("jam")


@pytest.mark.parametrize("code", ["token_expired", "token_revoked", "token_invalid", "bed_instance_mismatch"])
def test_a_rejected_stored_token_falls_through_to_the_prompt(stored, code):
    reply = {"ok": False, "code": code, "message": "no"}
    with patch.object(auth, "_wire_reconnect_client", return_value=_reconnect(reply)), \
         patch.object(auth, "_bed_authenticate", return_value=("ok", "tok-new", "jam")) as prompt, \
         patch.object(auth.member_lib, "set_current_moniker"):
        moniker = auth.authenticate(_args())
    assert moniker == "jam"
    prompt.assert_called_once()


def test_a_garbled_stored_token_falls_through_to_the_prompt(stored):
    reply = {"ok": False, "code": "garbled", "message": "bad"}
    with patch.object(auth, "_wire_reconnect_client", return_value=_reconnect(reply)), \
         patch.object(auth, "_bed_authenticate", return_value=("ok", "tok-new", "jam")) as prompt, \
         patch.object(auth.member_lib, "set_current_moniker"):
        auth.authenticate(_args())
    prompt.assert_called_once()


def test_bed_unavailable_on_the_check_stops_without_prompting(stored, capsys):
    reply = {"ok": False, "code": "bed_unavailable", "message": "down"}
    with patch.object(auth, "_wire_reconnect_client", return_value=_reconnect(reply)), \
         patch.object(auth, "_bed_authenticate") as prompt:
        moniker = auth.authenticate(_args())
    assert moniker is None
    prompt.assert_not_called()


def test_no_stored_session_prompts(stored):
    stored.stored_session_token.return_value = None
    with patch.object(auth, "_wire_reconnect_client") as wire, \
         patch.object(auth, "_bed_authenticate", return_value=("ok", "tok-new", "jam")) as prompt, \
         patch.object(auth.member_lib, "set_current_moniker"):
        auth.authenticate(_args())
    wire.assert_not_called()
    prompt.assert_called_once()


def test_an_older_installed_bed_without_stored_session_still_prompts(monkeypatch):
    """The installed bed may predate stored_session_token. Sign-in must fall back to the prompt, not crash."""
    import bed.tools.authenticate as bed_authenticate

    monkeypatch.delattr(bed_authenticate, "stored_session_token", raising=False)
    with patch.object(auth, "_bed_authenticate", return_value=("ok", "tok-new", "jam")) as prompt, \
         patch.object(auth.member_lib, "set_current_moniker"):
        moniker = auth.authenticate(_args())
    assert moniker == "jam"
    prompt.assert_called_once()
