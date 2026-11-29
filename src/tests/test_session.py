"""One sign-in path for the main menu and for subcommands (empyre town, empyre quests).

open_session() signs the member in through bed, with the pool the caller opened. load_player() selects the member's
player. The main menu and run_game() both call these, so a subcommand gets the same player and pool the menu does.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

session = importlib.import_module("empyre.session")
em = importlib.import_module("empyre.__main__")
lib = importlib.import_module("empyre.lib")


def _args():
    return argparse.Namespace(debug=False, verbose=False, databasename="zoid6test")


def test_open_session_returns_the_moniker_on_sign_in():
    pool = MagicMock()
    with patch.object(session.auth, "authenticate", return_value="alice"):
        assert session.open_session(_args(), pool) == "alice"


def test_open_session_refuses_when_sign_in_fails():
    pool = MagicMock()
    with patch.object(session.auth, "authenticate", return_value=None), \
         patch.object(session.io, "echo") as echo:
        assert session.open_session(_args(), pool) is None
    assert any("sign-in refused" in str(c.args[0]) for c in echo.call_args_list)


def test_load_player_selects_the_members_player():
    player = MagicMock()
    with patch.object(session.libplayer, "select", return_value=player) as select:
        got = session.load_player(_args(), MagicMock(), "alice")
    assert got is player
    assert select.call_args.kwargs["membermoniker"] == "alice"


def test_a_subcommand_runs_its_module_with_the_player_and_pool(monkeypatch):
    pool, player = MagicMock(), MagicMock()
    calls = []
    monkeypatch.setattr(session, "open_session", lambda args, p: "alice")
    monkeypatch.setattr(session, "load_player", lambda args, p, m: player)
    monkeypatch.setattr(lib, "runmodule", lambda a, m, **k: calls.append((m, k)) or True)
    args = lib.buildargs().parse_args(["town"])
    em.run_game(args)
    module, kwargs = calls[-1]
    assert module == "town"
    assert kwargs.get("player") is player


def test_empyre_quests_runs_the_quests_menu_with_the_player(monkeypatch):
    player = MagicMock()
    calls = []
    monkeypatch.setattr(session, "open_session", lambda args, p: "alice")
    monkeypatch.setattr(session, "load_player", lambda args, p, m: player)
    monkeypatch.setattr(lib, "runmodule", lambda a, m, **k: calls.append((m, k)) or True)
    args = lib.buildargs().parse_args(["quests"])
    em.run_game(args)
    module, kwargs = calls[-1]
    assert module == "quests"
    assert kwargs.get("player") is player


def test_a_plain_run_still_opens_the_main_menu(monkeypatch):
    calls = []
    monkeypatch.setattr(lib, "runmodule", lambda a, m, **k: calls.append(m) or True)
    args = lib.buildargs().parse_args([])
    em.run_game(args)
    assert calls[-1] == "main"
