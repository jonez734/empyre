"""The colony menu is built from menu_next MenuOptions in key mode.

C continues and leaves the menu. X also exits, with Q as its alias (owner decision: "allow X for exiting colony").
Digits 1-4 are grain, serfs, nobles and navigators; each only echoes its name today, and that is unchanged.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

colony_mod = importlib.import_module("empyre.colony.main")


def test_the_colony_options_are_menu_next_options():
    opts = colony_mod.colony_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_continue_the_four_digits_and_the_exit():
    opts = colony_mod.colony_menu_options(lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == sorted(["C", "1", "2", "3", "4", "X"])


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in colony_mod.colony_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_c_is_continue():
    opts = {o.letter: o for o in colony_mod.colony_menu_options(lambda *a, **k: None)}
    assert "continue" in opts["C"].label.lower()


def test_the_digits_are_grain_serfs_nobles_and_navigators():
    opts = {o.letter: o for o in colony_mod.colony_menu_options(lambda *a, **k: None)}
    assert "grain" in opts["1"].label.lower()
    assert "serf" in opts["2"].label.lower()
    assert "noble" in opts["3"].label.lower()
    assert "navigator" in opts["4"].label.lower()


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(colony_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_colony_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(colony_mod.main)
    assert "inputchar" not in src


def test_the_prompt_is_built_from_the_offered_options():
    src = inspect.getsource(colony_mod.main)
    assert "[C]" not in src, "the prompt key list must come from the options, not a literal"
