"""The dock menu is built from menu_next MenuOptions in key mode.

X is the exit, with Q as its alias. T trades, S opens the ship module, and R recruits a navigator. R was
accepted by the loop but never offered on the prompt or in the help, so it is now an option too.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

dock_mod = importlib.import_module("empyre.dock")


def test_the_dock_options_are_menu_next_options():
    opts = dock_mod.dock_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_t_s_r_and_the_exit():
    opts = dock_mod.dock_menu_options(lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == sorted(["T", "S", "R", "X"])


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in dock_mod.dock_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_r_recruits_a_navigator_and_is_offered():
    opts = {o.letter: o for o in dock_mod.dock_menu_options(lambda *a, **k: None)}
    assert "navigator" in opts["R"].label.lower()


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(dock_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_dock_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(dock_mod.main)
    assert "inputchar" not in src
