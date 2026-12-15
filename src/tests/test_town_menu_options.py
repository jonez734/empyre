"""The town menu is built from menu_next MenuOptions in key mode.

X is the exit (with Q as its alias). Train Serfs to Soldiers is E (enlist). Written before the change, so each
test fails on the current town/main.py, which still has Train Serfs on X and overrides the protected keys with ("Q",).
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

town_mod = importlib.import_module("empyre.town.main")


def test_the_town_options_are_menu_next_options():
    opts = town_mod.town_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_town_keys_plus_the_exit():
    opts = town_mod.town_menu_options(lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == sorted(["C", "L", "P", "R", "T", "E", "I", "Y", "?", "X"])  # "?" is the help option


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert opts["X"].label == "Exit Town"


def test_e_is_train_serfs_to_soldiers():
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: None)}
    assert "Train Serfs" in opts["E"].label
    assert opts["E"].module_path == "trainsoldiers"


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(town_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src
