from unittest.mock import patch

import importlib

market = importlib.import_module("empyre.market.main")


def _keys(*keys):
    """Stand-in for io.inputchoice: returns the keys in order, which menu_next key mode reads one at a time."""
    seq = list(keys)

    def reader(prompt, offered, default, help=None, **_kw):
        return seq.pop(0) if seq else "X"

    return reader


class DummyPlayer:
    """Minimal player stand-in for market.main().

    market.main() touches: .coins, .getresource, .adjust, .save, .status().
    """

    def __init__(self):
        self.coins = 1000
        self.resources = {
            "grain": {"name": "grain", "value": 412, "price": 0, "default": 0},
            "land": {"name": "land", "value": 65, "price": 0, "default": 0},
            "horses": {"name": "horses", "value": 80, "price": 0, "default": 0},
            "timber": {"name": "timber", "value": 25, "price": 0, "default": 0},
            "spices": {"name": "spices", "value": 150, "price": 0, "default": 0},
        }
        self.status_called = 0
        self.saved_count = 0
        self.adjust_count = 0

    def getresource(self, name, **kwargs):
        return dict(self.resources.get(name, {"name": name, "value": 0, "default": 0}))

    def adjust(self):
        self.adjust_count += 1
        return True

    def save(self, force=False, commit=True):
        self.saved_count += 1
        return True

    def status(self):
        self.status_called += 1


def _quiet_io():
    """Patch io.echo and io.heading to silence all market output."""
    return [
        patch("empyre.market.main.io.echo"),
        patch("empyre.lib.io.echo"),
    ]


class TestMarkethelp:
    def test_returns_false_when_no_player(self):
        assert market.markethelp() is False
        assert market.markethelp(player=None) is False

    def test_returns_true_with_player(self, test_args):
        player = DummyPlayer()
        with patch("empyre.market.main.io.echo"):
            assert market.markethelp(player=player) is True


class TestMainRejectsMissingPlayer:
    def test_returns_false_when_no_player(self, test_args):
        with patch("empyre.market.main.io.echo") as mock_echo:
            result = market.main(test_args)
        assert result is False
        error_calls = [str(c) for c in mock_echo.call_args_list]
        assert any("You do not exist" in c for c in error_calls)


class TestMainRegressionPlayerKwargs:
    """Regression: market.main must not pass `player` twice to io.inputchoice.

    play.py calls runmodule(args, x, player=player, **kwargs), so when
    market.main receives **kwargs it already contains player. Previously
    market.main then explicitly forwarded player=player, causing
    "got multiple values for keyword argument 'player'".
    """

    def test_does_not_raise_with_player_in_kwargs(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("X")),
            patch("empyre.market.main.read_menu", wraps=market.read_menu) as mock_read,
        ):
            result = market.main(test_args, player=player)

        assert result is True
        mock_read.assert_called_once()
        assert mock_read.call_args.kwargs["state"] is player

    def test_player_is_passed_once_when_kwargs_carries_it(self, test_args):
        """When **kwargs already carries player, the menu still receives it exactly once, via state=."""
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("X")),
            patch("empyre.market.main.read_menu", wraps=market.read_menu) as mock_read,
        ):
            market.main(test_args, player=player, pool="ignored-conn-pool")

        kw = mock_read.call_args.kwargs
        assert kw["state"] is player
        assert "player" not in kw
        assert list(kw.values()).count(player) == 1


class TestMainQuitFlow:
    def test_quit_returns_true_and_exits_loop(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("X")) as mock_inputchar,
        ):
            result = market.main(test_args, player=player)

        assert result is True
        mock_inputchar.assert_called_once()
        # No trades, no status, no adjust/save from the quit path itself.
        assert player.status_called == 0


class TestMainYourStatsFlow:
    def test_y_calls_status(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("Y", "X")),
        ):
            result = market.main(test_args, player=player)

        assert result is True
        assert player.status_called == 1

    def test_status_continues_loop_until_quit(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("Y", "Y", "X")),
        ):
            result = market.main(test_args, player=player)

        assert result is True
        assert player.status_called == 2


class TestMainTradeFlow:
    def test_grain_trade_invokes_trade_and_saves(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.libempyre.trade") as mock_trade,
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("G", "X")),
        ):
            result = market.main(test_args, player=player)

        assert result is True
        mock_trade.assert_called_once()
        # trade was called with (args, player, name, **res) — check name.
        trade_args = mock_trade.call_args
        assert trade_args.args[0] is test_args
        assert trade_args.args[1] is player
        assert trade_args.args[2] == "grain"
        assert trade_args.kwargs["shopmoniker"] == "market"
        assert trade_args.kwargs["market_base"] == 12
        assert trade_args.kwargs["market_divisor"] == 50
        # Trade path adjusts and saves the player.
        assert player.adjust_count == 1
        assert player.saved_count == 1

    def test_each_resource_letter_triggers_trade(self, test_args):
        for letter, resource in [
            ("G", "grain"),
            ("L", "land"),
            ("H", "horses"),
            ("T", "timber"),
            ("S", "spices"),
        ]:
            player = DummyPlayer()
            with (
                patch("empyre.market.main.io.echo"),
                patch("empyre.lib.io.echo"),
                patch("empyre.market.main.libempyre.setbottombar"),
                patch("empyre.market.main.libempyre.trade") as mock_trade,
                patch("empyre.market.main.io.inputchoice", side_effect=_keys(letter, "X")),
            ):
                result = market.main(test_args, player=player)

            assert result is True, f"failed for letter {letter}"
            mock_trade.assert_called_once()
            assert mock_trade.call_args.args[2] == resource, (
                f"wrong resource for letter {letter}"
            )
            assert mock_trade.call_args.kwargs["shopmoniker"] == "market"


def test_market_trade_refreshes_player_state_after_a_stale_quote(test_args):
    from empyre import lib as libempyre

    class ActivePlayer:
        moniker = "zz_market_refresh"

        def __init__(self):
            self.timber = 50
            self.coins = 100
            self.resources = {"timber": {"value": 50}, "coins": {"value": 100}}

        def setresourcevalue(self, name, value, allow_new=False):
            self.resources.setdefault(name, {"value": 0})["value"] = value
            setattr(self, name, value)
            return True

    player = ActivePlayer()
    bank_service = type("Bank", (), {"get_balance": lambda self, moniker: 900})()
    result = {"success": False, "price_changed": True, "unit": 27, "holding": 100,
              "message": "the price changed to 27 each; confirm again"}
    with patch("empyre.market.transaction.transact", return_value=result):
        got = libempyre._transact_on_player(
            test_args,
            player,
            "timber",
            1,
            "buy",
            26,
            0,
            bank_service,
            {},
            shopmoniker="market",
            market_base=25,
            market_divisor=50,
        )
    assert got["price_changed"] is True
    assert player.timber == 100
    assert player.resources["timber"]["value"] == 100
    assert player.coins == 900
    assert player.resources["coins"]["value"] == 900


class TestMainUnknownInput:
    def test_unknown_letter_does_not_break_loop(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.libempyre.setbottombar"),
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("Z", "X")),
        ):
            result = market.main(test_args, player=player)

        assert result is True
        assert player.status_called == 0


class TestMainHeadingAndBottomBar:
    def test_heading_and_setbottombar_called_once(self, test_args):
        player = DummyPlayer()

        with (
            patch("empyre.market.main.io.echo"),
            patch("empyre.lib.io.echo"),
            patch("empyre.market.main.util.heading") as mock_heading,
            patch("empyre.market.main.libempyre.setbottombar") as mock_sbb,
            patch("empyre.market.main.io.inputchoice", side_effect=_keys("X")),
        ):
            market.main(test_args, player=player)

        mock_heading.assert_called_once_with(": coin exchange :")
        mock_sbb.assert_called_once()
        # setbottombar is called with (args, "market", player=player)
        assert mock_sbb.call_args.args[0] is test_args
        assert mock_sbb.call_args.args[1] == "market"
        assert mock_sbb.call_args.kwargs.get("player") is player
