"""The shop shows an F1=Help fragment on the bottom bar while it runs, and removes it when it exits."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sm = importlib.import_module("empyre.town.ironworks.string_menu")
bottombar = importlib.import_module("bbsengine6.bottombar")
FRAGMENT = "F1=Help"


def _run_shop_with(registry_items_during):
    player = SimpleNamespace(moniker="zz_p")
    seen = {}

    def fake_inputchoice(*a, **k):
        seen["during"] = FRAGMENT in list(registry_items_during())
        return "X"

    with patch.object(sm.io, "inputchoice", side_effect=fake_inputchoice):
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    return seen


def test_the_help_fragment_is_on_the_bar_while_the_shop_runs():
    with patch.object(sm, "add_help_fragment") as add, patch.object(sm, "remove_help_fragment"):
        _run_shop_with(lambda: [])
    add.assert_called_once()


def test_the_help_fragment_is_removed_when_the_shop_exits():
    with patch.object(sm, "add_help_fragment"), patch.object(sm, "remove_help_fragment") as remove:
        _run_shop_with(lambda: [])
    remove.assert_called_once()


def test_the_fragment_is_removed_even_if_the_shop_raises():
    player = SimpleNamespace(moniker="zz_p")
    with patch.object(sm, "add_help_fragment"), patch.object(sm, "remove_help_fragment") as remove, \
         patch.object(sm.io, "inputchoice", side_effect=RuntimeError("boom")):
        try:
            sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
        except RuntimeError:
            pass
    remove.assert_called_once()


def test_the_fragment_is_the_text_f1_help():
    assert sm.HELP_FRAGMENT == "F1=Help"


def test_adding_twice_does_not_duplicate_the_fragment():
    registry = bottombar.FragmentRegistry(name="test")
    sm.add_help_fragment(registry=registry)
    sm.add_help_fragment(registry=registry)
    assert list(registry.items).count(sm.HELP_FRAGMENT) == 1


def test_removing_the_fragment_leaves_the_bar_without_it():
    registry = bottombar.FragmentRegistry(name="test")
    sm.add_help_fragment(registry=registry)
    sm.remove_help_fragment(registry=registry)
    assert sm.HELP_FRAGMENT not in list(registry.items)
