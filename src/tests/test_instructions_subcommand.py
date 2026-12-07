"""instructions is a subcommand (empyre instructions) but not a default module.

A plain empyre run still starts the same modules, and the main menu's I row still reaches instructions. The subcommand
signs in and loads a player like the other subcommands.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

from empyre import __main__ as em
from empyre import lib as empyre_lib


def test_instructions_is_a_subcommand():
    assert "instructions" in empyre_lib.SUBCOMMANDS


def test_instructions_is_not_a_default_module():
    assert "instructions" not in empyre_lib.DEFAULT_MODULES


def test_default_modules_are_unchanged():
    assert empyre_lib.DEFAULT_MODULES == (
        "market",
        "weather",
        "disaster",
        "harvest",
        "town",
        "combat",
        "shipyard",
        "dock",
        "investments",
        "endofturnreport",
    )


def test_empyre_instructions_parses_to_the_instructions_subcommand():
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["instructions"])
    assert args._subparser == "instructions"


def test_a_plain_run_does_not_select_instructions():
    parser = empyre_lib.buildargs()
    args = parser.parse_args([])
    assert args._subparser is None


def test_the_instructions_subparser_attaches_its_buildargs():
    mod = importlib.import_module("empyre.instructions")
    assert callable(mod.buildargs)


def _run(argv):
    """Run run_game() for argv and return the module names it ran. Session and runmodule are patched."""
    parser = empyre_lib.buildargs()
    args = parser.parse_args(argv)
    calls = []
    with (
        patch.object(
            empyre_lib, "runmodule", side_effect=lambda a, m, **k: calls.append(m) or True
        ),
        patch("empyre.session.open_session", return_value="alice"),
        patch("empyre.session.load_player", return_value=MagicMock()),
        patch("empyre.__main__.database.context_pool") as cp,
    ):
        cp.return_value.__enter__.return_value = MagicMock()
        em.run_game(args)
    return calls


def test_empyre_instructions_runs_the_instructions_module_not_the_main_menu():
    assert _run(["instructions"]) == ["instructions"]


def test_a_plain_run_still_opens_the_main_menu():
    assert _run([]) == ["main"]


def test_instructions_main_returns_true_with_a_player():
    mod = importlib.import_module("empyre.instructions")
    with patch.object(mod.bbsengine.util, "filedisplay") as fd:
        result = mod.main(argparse.Namespace(debug=False), player=MagicMock())
    assert result is True
    fd.assert_called_once()


def test_empyre_instructions_does_not_sign_in_or_load_a_player():
    """instructions only shows text. It needs no bed sign-in and no player, so it must not call either."""
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["instructions"])
    with (
        patch.object(empyre_lib, "runmodule", return_value=True) as rm,
        patch("empyre.session.open_session") as open_session,
        patch("empyre.session.load_player") as load_player,
        patch("empyre.__main__.database.context_pool") as cp,
    ):
        em.run_game(args)
    open_session.assert_not_called()
    load_player.assert_not_called()
    cp.assert_not_called()
    assert rm.call_args.args[1] == "instructions"


def test_other_subcommands_still_sign_in():
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["town"])
    with (
        patch.object(empyre_lib, "runmodule", return_value=True),
        patch("empyre.session.open_session", return_value="alice") as open_session,
        patch("empyre.session.load_player", return_value=MagicMock()),
        patch("empyre.__main__.database.context_pool") as cp,
    ):
        cp.return_value.__enter__.return_value = MagicMock()
        em.run_game(args)
    open_session.assert_called_once()
