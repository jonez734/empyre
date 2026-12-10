"""The market menu is built from menu_next MenuOptions in key mode.

Each trade is keyed by the first letter of its resource, Y shows the player's stats, and X is the exit with Q as
its alias. A trade keyed X would clash with the exit, so it is refused at build time.
"""

import inspect
from unittest.mock import patch

import pytest
from bbsengine6.menu_next import MenuOption

import importlib

market = importlib.import_module("empyre.market.main")


def _opts():
    return {o.letter: o for o in market.market_menu_options(lambda *a, **k: None)}


def test_the_market_options_are_menu_next_options():
    opts = market.market_menu_options(lambda *a, **k: None)
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_the_option_keys_are_the_trades_plus_y_and_x():
    assert sorted(_opts()) == sorted(["G", "L", "H", "T", "S", "Y", "X"])


def test_x_is_the_exit_and_q_its_alias():
    opts = _opts()
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_y_is_your_stats():
    assert "stats" in _opts()["Y"].label.lower()


def test_a_trade_keyed_x_is_refused_at_build_time():
    with patch.object(market, "TRADES", [("xylophone", 1, 1)]):
        with pytest.raises(ValueError):
            market.market_menu_options(lambda *a, **k: None)


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(market.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src
    assert "inputchar" not in src
