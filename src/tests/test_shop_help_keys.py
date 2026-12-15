"""The Iron Works shares the generic help: its help option answers "?", KEY_F1 shows the same help, and the bottom bar
fragment comes from bbsengine6's help_keys.
"""

import importlib
from unittest.mock import patch

import pytest

sm = importlib.import_module("empyre.town.ironworks.string_menu")
help_keys = importlib.import_module("bbsengine6.help_keys")


@pytest.mark.unit
def test_the_fragment_is_the_generic_one():
    assert sm.HELP_FRAGMENT == help_keys.HELP_FRAGMENT == "F1=Help"


@pytest.mark.unit
def test_the_shop_fragment_helpers_are_the_generic_ones():
    assert sm.add_help_fragment is help_keys.add_help_fragment
    assert sm.remove_help_fragment is help_keys.remove_help_fragment


@pytest.mark.unit
def test_the_shop_help_option_runs_show_help_and_nothing_else():
    shown = []
    opt = help_keys.help_option(lambda **kw: shown.append(kw))
    assert opt.letter == "?"
    opt.action(None)
    assert shown == [{}]


@pytest.mark.unit
def test_question_mark_in_the_shop_calls_show_help():
    """The shop's ? goes through the same help callback as F1 (the prompt's help=show_help)."""
    seen = []
    with patch.object(sm, "show_help", side_effect=lambda **kw: seen.append("help")):
        with patch.object(sm.io, "inputchoice", side_effect=["?", "X"]):
            sm._shop_loop(None, None, "BSLX", None)
    assert seen == ["help"]
