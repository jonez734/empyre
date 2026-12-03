"""The investments menu is built from menu_next MenuOptions in key mode.

Each priced resource is an option keyed A, B, C... by its position, as the old loop did. Y shows the player's stats.
X is the exit, with Q as its alias. An item whose key would be X is refused at build time.
"""

import importlib
import inspect
from unittest.mock import patch

import pytest
from bbsengine6.menu_next import MenuOption

inv_mod = importlib.import_module("empyre.investments")


class DummyPlayer:
    def __init__(self, resources=None):
        self.coins = 1000
        self.resources = resources if resources is not None else {
            "coins": {"name": "coins", "price": 1},
            "soldiers": {"name": "soldiers", "price": 20},
            "nobles": {"name": "nobles", "price": 25000},
            "land": {"name": "land"},  # no price: not an investment
        }
        self.status_called = 0

    def status(self):
        self.status_called += 1

    def getresource(self, name, **kwargs):
        return dict(self.resources.get(name, {"name": name}))


def _menu(player, run=None, quit_action=None):
    return inv_mod.investment_menu_options(
        player, run or (lambda *a, **k: None), quit_action=quit_action
    )


def test_the_investment_options_are_menu_next_options():
    opts = _menu(DummyPlayer())
    assert opts and all(isinstance(o, MenuOption) for o in opts)


def test_items_are_keyed_by_position_then_y_and_x():
    opts = _menu(DummyPlayer())
    assert [o.letter for o in opts] == ["A", "B", "C", "Y", "X"]


def test_x_is_the_exit_and_q_its_alias():
    opts = {o.letter: o for o in _menu(DummyPlayer())}
    assert "Q" in opts["X"].aliases
    assert "exit" in opts["X"].label.lower()


def test_y_is_your_stats():
    opts = {o.letter: o for o in _menu(DummyPlayer())}
    assert "stats" in opts["Y"].label.lower()


def test_an_item_keyed_x_is_refused_at_build_time():
    # 24 priced items: the 24th letter is X.
    resources = {f"item{i}": {"name": f"item{i}", "price": 1} for i in range(24)}
    with pytest.raises(ValueError):
        _menu(DummyPlayer(resources))


def test_the_menu_is_read_in_key_mode_without_an_override():
    src = inspect.getsource(inv_mod.main)
    assert "read_menu(" in src and 'mode="key"' in src
    assert "protected=" not in src


def test_the_investments_menu_no_longer_uses_the_inputchar_loop():
    src = inspect.getsource(inv_mod.main)
    assert "inputchar" not in src


def test_main_does_not_pass_player_twice_when_kwargs_carries_it():
    """Regression: 'got multiple values for keyword argument player'.

    runmodule passes player=... and main() receives it again inside **kwargs. The menu must take it once.
    """
    player = DummyPlayer()
    captured = {}

    def fake_read_menu(prompt, spec, **kwargs):
        captured.update(kwargs)
        from bbsengine6.menu_next import Choice

        return Choice("X", None, None, None)

    with (
        patch("empyre.investments.io.echo"),
        patch("empyre.investments.util.heading"),
        patch("empyre.investments.read_menu", side_effect=fake_read_menu),
    ):
        result = inv_mod.main(None, player=player, pool="ignored")

    assert result is True
    assert captured.get("state") is player
