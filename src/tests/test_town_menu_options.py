"""The town menu is built from menu_next MenuOptions in key mode, with Q as the protected exit.

X stays "Train Serfs to Soldiers" (protected=("Q",) keeps X from being the exit). Written before the
conversion: each assertion fails on the current town/main.py.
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
    assert sorted(o.letter for o in opts) == sorted(["C", "L", "P", "R", "T", "X", "Y", "Q"])


def test_q_is_the_exit_and_x_is_train_serfs():
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: None)}
    assert "Train Serfs" in opts["X"].label
    assert opts["Q"].label.startswith("Return")


def test_each_town_option_carries_its_module():
    opts = {o.letter: o for o in town_mod.town_menu_options(lambda *a, **k: None)}
    assert opts["C"].module_path == "naturaldisasterbank"
    assert opts["X"].module_path == "trainsoldiers"


def test_the_menu_is_read_in_key_mode_with_q_protected():
    src = inspect.getsource(town_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src and 'protected=("Q",)' in src
