"""The main menu is built from menu_next MenuOptions in key mode.

Written before the conversion: each assertion fails on the current main.py and passes once the menu is a
Registry-backed key-mode menu. The exit is X, with Q as its alias (the protected pair in key mode).
"""

import importlib

import pytest

from bbsengine6.menu_next import MenuOption

main_mod = importlib.import_module("empyre.main")


def test_the_menu_exposes_its_options_as_menu_next_options():
    opts = main_mod.main_menu_options(lambda *a, **k: None)
    assert opts, "main_menu_options returned nothing"
    assert all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_seven_menu_keys_plus_the_exit():
    opts = main_mod.main_menu_options(lambda *a, **k: None)
    letters = sorted(o.letter for o in opts)
    assert letters == sorted(["I", "M", "N", "L", "P", "T", "Y", "X"])


def test_x_is_the_exit_and_q_is_its_alias():
    opts = {o.letter: o for o in main_mod.main_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "Q" not in opts


@pytest.mark.parametrize("letter,module", [("I", "instructions"), ("N", "shownews"), ("T", "town")])
def test_each_option_carries_its_module(letter, module):
    opts = {o.letter: o for o in main_mod.main_menu_options(lambda *a, **k: None)}
    assert opts[letter].module_path == module


def test_the_menu_is_read_in_key_mode():
    import inspect
    src = inspect.getsource(main_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
