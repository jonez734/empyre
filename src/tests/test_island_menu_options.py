"""The island menu is built from menu_next MenuOptions in key mode.

X is the exit, with Q as its alias, and S (set sail to mainland) is the only other option. The menu is read
with read_menu(mode="key"), like town, so the protected exit keys are enforced by the engine.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

island_mod = importlib.import_module("empyre.island.main")


def test_the_island_options_are_menu_next_options():
    opts = island_mod.island_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_island_keys_plus_the_exit():
    # A assembles forts from the island's timber; S sails; X exits.
    opts = island_mod.island_menu_options(lambda *a, **k: None)
    # A assembles forts; C and R install and remove cannons; S sails; X exits.
    assert sorted(o.letter for o in opts) == ["A", "C", "R", "S", "X"]


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in island_mod.island_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_s_is_set_sail_to_mainland():
    opts = {o.letter: o for o in island_mod.island_menu_options(lambda *a, **k: None)}
    assert "mainland" in opts["S"].label.lower()


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(island_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_island_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(island_mod.main)
    assert "inputchar" not in src
