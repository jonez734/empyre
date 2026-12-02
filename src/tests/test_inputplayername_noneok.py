"""An empty entry is "no selection" when the caller passes noneok=True, instead of a rejected moniker.

Regression: inputplayername() ran verifyPlayerNameFound on the empty buffer. That finds no player named "", so the
Enter beeped and re-prompted, and "Attack Whom?" could never return None (combat's "no attack.").
"""

import argparse
import importlib
from unittest.mock import patch

player = importlib.import_module("empyre.player")


class _Ctx:
    def __init__(self, value=None):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *a):
        return False


def _capture_verify(**call_kwargs):
    """Run inputplayername with io.inputstring stubbed; return (result, the verify it was given)."""
    seen = {}

    def fake_inputstring(prompt, oldvalue, **kwargs):
        seen["verify"] = kwargs["verify"]
        return ""

    with patch.object(player.database, "connect", return_value=_Ctx()), \
         patch.object(player, "completemoniker", return_value=None), \
         patch.object(player.io, "inputstring", side_effect=fake_inputstring), \
         patch.object(player.io, "echo"):
        result = player.inputplayername("Attack Whom? >> ", args=argparse.Namespace(), pool=object(), **call_kwargs)
    return result, seen["verify"]


def test_empty_entry_with_noneok_is_accepted_without_a_lookup():
    with patch.object(player, "verifyPlayerNameFound", return_value=False) as lookup:
        _, verify = _capture_verify(noneok=True)
        assert verify("") is True
        lookup.assert_not_called()


def test_a_non_empty_name_still_goes_through_the_lookup():
    with patch.object(player, "verifyPlayerNameFound", return_value=False) as lookup:
        _, verify = _capture_verify(noneok=True)
        assert verify("nobody") is False
        lookup.assert_called_once()


def test_empty_entry_without_noneok_is_still_looked_up():
    with patch.object(player, "verifyPlayerNameFound", return_value=False) as lookup:
        _, verify = _capture_verify()
        assert verify("") is False
        lookup.assert_called_once()
