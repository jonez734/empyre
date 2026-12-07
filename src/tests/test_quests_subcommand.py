"""quests is a subcommand (empyre quests) but not a default module: a plain empyre run does not start the quests menu."""

import argparse
import importlib

from empyre import lib as empyre_lib


def test_quests_is_a_subcommand():
    assert "quests" in empyre_lib.SUBCOMMANDS


def test_quests_is_not_a_default_module():
    assert "quests" not in empyre_lib.DEFAULT_MODULES


def test_default_modules_are_the_previous_ten_modules():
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


def test_empyre_quests_parses_to_the_quests_subcommand():
    parser = empyre_lib.buildargs()
    args = parser.parse_args(["quests"])
    assert args._subparser == "quests"


def test_a_plain_run_does_not_select_quests():
    parser = empyre_lib.buildargs()
    args = parser.parse_args([])
    assert args._subparser is None


def test_the_quests_subparser_attaches_its_buildargs():
    mod = importlib.import_module("empyre.quests.main")
    assert callable(mod.buildargs)


def test_quests_main_receives_the_player_from_kwargs():
    """quest_run needs the player for player.save(); the menu must be given one from kwargs."""
    import inspect

    mod = importlib.import_module("empyre.quests.main")
    sig = inspect.signature(mod.main)
    assert "kwargs" in sig.parameters
    src = inspect.getsource(mod.main)
    assert 'kwargs["player"]' in src or "kwargs.get(\"player\"" in src or '"player" in kwargs' in src


def test_quests_main_runs_with_a_player_and_no_menu_choice(monkeypatch):
    """Smoke: with the menu answered X at once, main returns without error when a player is given."""
    from unittest.mock import MagicMock

    mod = importlib.import_module("empyre.quests.main")
    choices = iter([MagicMock(key="X")])
    monkeypatch.setattr(mod, "read_menu", lambda *a, **k: next(choices))
    monkeypatch.setattr(mod.libempyre, "setbottombar", lambda *a, **k: None)
    monkeypatch.setattr(mod.util, "heading", lambda *a, **k: None)
    monkeypatch.setattr(mod.io, "echo", lambda *a, **k: None)
    monkeypatch.setattr(mod.module, "checkmodule", lambda *a, **k: False)
    result = mod.main(argparse.Namespace(debug=False), player=MagicMock())
    assert result is None


def test_the_quests_package_is_its_menu():
    """'empyre quests' resolves to the package. It must expose the menu's main, not a wrapper that runs the main
    menu: the package re-exports quests/main.py, as town/ does."""
    import importlib as il

    pkg = il.import_module("empyre.quests")
    menu = il.import_module("empyre.quests.main")
    assert pkg.main is menu.main
    assert pkg.main.__module__ == "empyre.quests.main"
