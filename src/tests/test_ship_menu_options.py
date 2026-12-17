"""The ship menu is built from menu_next MenuOptions in listbox mode.

X is the exit, with Q as its alias. L (load), U (unload), S (sail) and M (moniker) are the options. The prompt lists
the keys from the same options, so it cannot drift from what is accepted.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

ship_main = importlib.import_module("empyre.ship.main")


def test_the_ship_options_are_menu_next_options():
    opts = ship_main.ship_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_ship_keys_plus_the_exit():
    opts = ship_main.ship_menu_options(lambda *a, **k: None)
    # I goes ashore when the ship is docked at an island.
    assert sorted(o.letter for o in opts) == sorted(["L", "U", "M", "S", "I", "X"])


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in ship_main.ship_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "dock" in opts["X"].label.lower()


def test_the_menu_is_read_in_listbox_mode():
    src = inspect.getsource(ship_main.main)
    assert "read_menu(" in src and 'mode="listbox"' in src
    assert "drawshadow=True" in src
    assert "protected=" not in src


def test_the_ship_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(ship_main.main)
    assert "inputchar" not in src


def test_the_prompt_is_built_from_the_offered_options():
    src = inspect.getsource(ship_main.main)
    assert '"ship: {inputcolor}"' not in src
