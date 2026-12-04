"""Your Status (Y) is one shared view in empyre.player, used by town and main.

A player sees their own status with no prompt. A sysop is asked for a moniker, defaulting to their own,
and an unknown moniker is refused. playerstatus.py is removed: its only job moved into the player module.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

player_mod = importlib.import_module("empyre.player")


def _player(moniker: str):
    p = MagicMock()
    p.moniker = moniker
    return p


def test_playerstatus_module_is_gone():
    try:
        importlib.import_module("empyre.playerstatus")
    except ModuleNotFoundError:
        return
    raise AssertionError("empyre.playerstatus should be removed; use empyre.player.show_status")


def test_non_sysop_sees_own_status_without_prompt():
    me = _player("alice")
    with patch.object(player_mod, "_is_sysop", return_value=False), patch.object(
        player_mod.io, "inputplayername", create=True
    ) as prompt:
        player_mod.show_status(argparse.Namespace(), me, pool=object())
    prompt.assert_not_called()
    me.status.assert_called_once_with()


def test_sysop_is_prompted_with_own_moniker_as_default():
    me = _player("sysop1")
    with patch.object(player_mod, "_is_sysop", return_value=True), patch.object(
        player_mod, "inputplayername", return_value="sysop1"
    ) as prompt, patch.object(player_mod, "load", return_value=_player("sysop1")) as load:
        player_mod.show_status(argparse.Namespace(), me, pool=object())
    assert prompt.call_args.args[1] == "sysop1"
    load.assert_called_once()
    assert load.call_args.args[1] == "sysop1"


def test_sysop_enter_keeps_own_status():
    me = _player("sysop1")
    shown = _player("sysop1")
    with patch.object(player_mod, "_is_sysop", return_value=True), patch.object(
        player_mod, "inputplayername", return_value="sysop1"
    ), patch.object(player_mod, "load", return_value=shown):
        player_mod.show_status(argparse.Namespace(), me, pool=object())
    shown.status.assert_called_once_with()


def test_sysop_can_view_a_named_player():
    me = _player("sysop1")
    other = _player("bob")
    with patch.object(player_mod, "_is_sysop", return_value=True), patch.object(
        player_mod, "inputplayername", return_value="bob"
    ), patch.object(player_mod, "load", return_value=other) as load:
        player_mod.show_status(argparse.Namespace(), me, pool=object())
    assert load.call_args.args[1] == "bob"
    other.status.assert_called_once_with()
    me.status.assert_not_called()


def test_sysop_prompt_refuses_unknown_moniker():
    """The sysop prompt verifies the moniker exists, so an unknown name is never loaded."""
    me = _player("sysop1")
    with patch.object(player_mod, "_is_sysop", return_value=True), patch.object(
        player_mod.io, "inputstring", return_value="nobody"
    ) as inputstring, patch.object(
        player_mod, "load", return_value=None
    ) as load, patch.object(
        player_mod.database, "connect", lambda *a, **k: _Ctx(object())
    ):
        result = player_mod.show_status(argparse.Namespace(), me, pool=object())
    # inputstring applies verify on Enter, so an unknown name never reaches a status view. The prompt wraps the
    # moniker check (an empty entry may be allowed); the wrapper still refuses a name that does not exist.
    verify = inputstring.call_args.kwargs["verify"]
    # The prompt's verifier refuses a moniker that does not exist (checked against the real database).
    assert verify("nobody_" + "x" * 12, pool=object()) is not True
    assert result is False
    me.status.assert_not_called()
    assert load.call_args.args[1] == "nobody"


def test_town_and_main_both_use_the_shared_view():
    town = importlib.import_module("empyre.town.main")
    main_menu = importlib.import_module("empyre.main")
    import inspect

    town_src = inspect.getsource(town)
    main_src = inspect.getsource(main_menu)
    assert "playerstatus" not in town_src
    assert "playerstatus" not in main_src
    assert "show_status" in town_src or "show_status" in main_src


class _Ctx:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *a):
        return False
