"""The quests menu is built from menu_next MenuOptions in key mode.

X is the exit, with Q as its alias. ? shows the quest list; it is help, not a quest (the old loop indexed the list with
ord('?'), so ? started an unrelated quest). Each runnable quest is a digit, mapped explicitly by its position in the list.
With no runnable quest, the menu offers only ? and X.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

quests_main = importlib.import_module("empyre.quests.main")


def _q(title):
    return {"title": title, "callback": None}


def test_the_quest_options_are_menu_next_options():
    opts = quests_main.quest_menu_options([_q("A")], lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in quests_main.quest_menu_options([_q("A")], lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower() or "quit" in opts["X"].label.lower()


def test_question_mark_is_help_and_is_not_a_quest():
    opts = {o.letter: o for o in quests_main.quest_menu_options([_q("A"), _q("B")], lambda *a, **k: None)}
    assert "?" in opts
    assert "help" in opts["?"].label.lower()


def test_each_runnable_quest_is_a_digit_mapped_by_position():
    run_calls = []
    opts = quests_main.quest_menu_options(
        [_q("First"), _q("Second"), _q("Third")],
        lambda index: run_calls.append(index),
    )
    by_letter = {o.letter: o for o in opts}
    assert sorted(k for k in by_letter if k.isdigit()) == ["1", "2", "3"]
    by_letter["2"].action(None)
    by_letter["3"].action(None)
    assert run_calls == [1, 2], "digit 2 must start the second runnable quest, by position"


def test_with_no_runnable_quest_only_help_and_exit_are_offered():
    opts = quests_main.quest_menu_options([], lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == ["?", "X"]


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(quests_main.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_quests_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(quests_main.main)
    assert "inputchar" not in src
    assert "ord(ch)" not in src, "the digit must not be turned into an index with ord()"
