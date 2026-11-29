"""The ship edit loop is built from menu_next MenuOptions in key mode.

Q is the exit, with X as the protected key (exit moves to X, Q is its alias). N, O, A and K are the edit keys. The
prompt lists the keys from the same options.
"""

import importlib
import inspect

from bbsengine6.menu_next import MenuOption

lib = importlib.import_module("empyre.ship.lib")


def test_the_edit_options_are_menu_next_options():
    opts = lib.ship_edit_options({"N": lambda: None, "A": lambda: None, "K": lambda: None})
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_edit_keys_are_the_reachable_keys_and_the_exit():
    """Only keys the loop accepted from a real keypress: N (name), A (navigator), K (kind), and the exit.

    O (owner) and M had no action; L and U were never accepted by the old prompt, so their branches were unreachable.
    """
    opts = lib.ship_edit_options({"N": lambda: None, "A": lambda: None, "K": lambda: None}, quit_action=None)
    assert sorted(o.letter for o in opts) == sorted(["N", "A", "K", "X"])


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in lib.ship_edit_options({"N": lambda: None, "A": lambda: None, "K": lambda: None})}
    assert "Q" in opts["X"].aliases


def test_the_loop_reads_in_key_mode_without_an_override():
    src = inspect.getsource(lib._edit)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_loop_no_longer_uses_inputchar():
    src = inspect.getsource(lib._edit)
    assert "inputchar" not in src
