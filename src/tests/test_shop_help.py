"""? and F1 open the same help on the shop. ? is in the offered letters, so it is a key the prompt accepts."""

import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sm = importlib.import_module("empyre.town.ironworks.string_menu")


def test_question_mark_is_offered_on_the_shop_for_every_player():
    assert "?" in sm.choice_letters(sysop=False, owner=False)
    assert "?" in sm.choice_letters(sysop=True, owner=True)


def test_the_prompt_is_given_a_help_callback():
    player = SimpleNamespace(moniker="zz_p")
    with patch.object(sm.io, "inputchoice", return_value="X") as ic:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    assert callable(ic.call_args.kwargs["help"])


def test_question_mark_is_passed_to_the_prompt_as_an_accepted_key():
    """? must be one of the characters the prompt accepts, so typing it reaches the help callback."""
    player = SimpleNamespace(moniker="zz_p")
    with patch.object(sm.io, "inputchoice", return_value="X") as ic:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    assert "?" in ic.call_args.args[1]


def test_question_mark_and_f1_reach_the_same_help_callback():
    """The engine's F1 calls the help callback; ? must reach that same callback. The loop passes one callback for both."""
    player = SimpleNamespace(moniker="zz_p")
    with patch.object(sm.io, "inputchoice", return_value="X") as ic:
        sm.run_loop(MagicMock(), player, sysop=False, owner=False, pool=None)
    passed = ic.call_args.kwargs["help"]
    assert passed is sm.show_help


def test_the_help_text_lists_the_shop_letters_and_the_help_key():
    text = []
    with patch.object(sm.io, "echo", side_effect=lambda *a, **k: text.append(str(a[0]) if a else "")):
        sm.show_help()
    joined = " ".join(text)
    assert "? or F1" in joined
    assert "L list" in joined
