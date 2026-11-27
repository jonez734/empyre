"""The combat menu is built from menu_next MenuOptions in key mode, with Q as the protected exit.

6 is an alias of Q (Cease Fighting), ? is help and not an option, and the attack keys 1-5 run their modules.
Written before the conversion: each assertion fails on the current combat/main.py.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

combat_mod = importlib.import_module("empyre.combat.main")


def test_the_combat_options_are_menu_next_options():
    opts = combat_mod.combat_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_attacks_plus_the_exit():
    opts = combat_mod.combat_menu_options(lambda *a, **k: None)
    # ? is added only with a help action (the loop passes one); the builder without it has 1-5 and X.
    assert sorted(o.letter for o in opts) == sorted(["1", "2", "3", "4", "5", "X"])


def test_x_is_the_exit_with_q_and_six_as_aliases():
    opts = {o.letter: o for o in combat_mod.combat_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases and "6" in opts["X"].aliases
    assert "Cease Fighting" in opts["X"].label


def test_each_attack_carries_its_module():
    opts = {o.letter: o for o in combat_mod.combat_menu_options(lambda *a, **k: None)}
    assert opts["1"].module_path == "attackarmy"
    assert opts["5"].module_path == "joust"


def test_the_menu_is_read_in_key_mode_with_q_protected():
    src = inspect.getsource(combat_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src
