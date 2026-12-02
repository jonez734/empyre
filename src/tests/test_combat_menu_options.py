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


def test_question_mark_is_offered_only_with_a_help_action():
    without = {o.letter for o in combat_mod.combat_menu_options(lambda *a, **k: None)}
    with_help = {
        o.letter
        for o in combat_mod.combat_menu_options(lambda *a, **k: None, help_action=lambda _s=None: None)
    }
    assert "?" not in without
    assert "?" in with_help


def test_question_mark_runs_the_shared_combat_help():
    called = []
    opts = combat_mod.combat_menu_options(
        lambda *a, **k: None,
        help_action=lambda _state=None: called.append("help"),
    )
    help_opt = next(o for o in opts if o.letter == "?")
    help_opt.action(None)
    assert called == ["help"]


def test_f1_and_question_mark_both_resolve_to_combathelp():
    # F1 is read_menu's help= callback; ? is the help_action. Both must be the one module-level function.
    src = inspect.getsource(combat_mod.main)
    assert "help=combathelp" in src
    assert "showhelp" in src and "combathelp()" in inspect.getsource(combat_mod.main)
    assert callable(combat_mod.combathelp)


def test_main_passes_help_and_help_action_to_read_menu():
    src = inspect.getsource(combat_mod.main)
    assert "help_action=showhelp" in src
    assert "help=combathelp" in src
