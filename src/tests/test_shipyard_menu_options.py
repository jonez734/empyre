"""The shipyard menu is built from menu_next MenuOptions in key mode.

B builds a ship and Q is the exit. The exit moves from Q to X, with Q kept as its alias, so X and Q are the protected
exit keys. The prompt lists the keys from the same options.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

shipyard = importlib.import_module("empyre.shipyard")


def test_the_shipyard_options_are_menu_next_options():
    opts = shipyard.shipyard_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_build_and_the_exit():
    opts = shipyard.shipyard_menu_options(lambda *a, **k: None)
    assert sorted(o.letter for o in opts) == ["B", "X"]


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in shipyard.shipyard_menu_options(lambda *a, **k: None)}
    assert "Q" in opts["X"].aliases
    assert "quit" in opts["X"].label.lower() or "exit" in opts["X"].label.lower()


def test_b_is_build_ship():
    opts = {o.letter: o for o in shipyard.shipyard_menu_options(lambda *a, **k: None)}
    assert "build" in opts["B"].label.lower()


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(shipyard.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_shipyard_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(shipyard.main)
    assert "inputchar" not in src


def test_the_prompt_is_built_from_the_offered_options():
    src = inspect.getsource(shipyard.main)
    assert 'shipyard: {inputcolor}' not in src
