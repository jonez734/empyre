"""The Iron Works trade is a thin caller of bbsengine6's shop trade: the shop's side (price, stock) moves once, in
bbsengine6; empyre keeps the player's items and the coin legs.

Mock-based: these pin the contract and the single move of stock. The live behaviour (the price race, one transaction,
the refusals) is covered by the DB-backed tests that run against zoid6test.
"""

import inspect
from unittest.mock import MagicMock, patch

import pytest
from bbsengine6.shop import trade as shop_trade

from empyre import trade_core
from empyre.town.ironworks import service as shop


def test_the_shop_side_is_delegated_to_bbsengine6_trade():
    """The shop's side runs through bbsengine6's buy/sell, not a copy in empyre. Checked by behaviour: the buy and the
    sell are the ones the shop caller reaches, so a patched bbsengine6 trade is the one that runs."""
    seen = []

    def fake(conn, shop_name, item, count, confirmed_unit, coin_leg, **kwargs):
        seen.append(shop_name)
        return {"success": True, "message": "ok", "unit": confirmed_unit, "total": count * confirmed_unit}

    conn = MagicMock()
    with patch.object(shop.database, "connect") as connect, \
            patch.object(trade_core, "PlayerResourceStock") as player_items, \
            patch.object(shop.building_service, "shop_consistency_error", return_value=None), \
            patch.object(shop.building_service, "bank_account", return_value="ironworks_bank"), \
            patch.object(shop.ironworks_seed, "fee_percent", return_value=0), \
            patch("bbsengine6.shop.trade.buy", side_effect=fake), \
            patch("bbsengine6.shop.trade.sell", side_effect=fake), \
            patch.object(trade_core, "sync_player_coins", return_value=100):
        connect.return_value.__enter__.return_value = conn
        shop._trade(MagicMock(), "p", "cannons", 1, "buy", 10, pool=None)
    assert seen == [shop.SHOP]
    player_items.return_value.lock.assert_called_once_with(conn)


def test_empyre_does_not_select_the_shop_price_itself():
    """The price query lives in bbsengine6 now; the caller must not read shop.__shop_item."""
    src = inspect.getsource(shop._trade)
    assert "shop.__shop_item" not in src


def test_a_price_change_maps_to_the_existing_refusal_shape():
    """A TradeRefused for a moved price keeps the message and the fields the menu reads."""
    err = shop_trade.TradeRefused("the price changed to 30 each; confirm again", price_changed=True, unit=30)
    out = shop._refusal(err)
    assert out["success"] is False
    assert out["price_changed"] is True
    assert out["unit"] == 30
    assert "price changed" in out["message"]


def test_an_ordinary_refusal_maps_without_a_price_change_flag():
    out = shop._refusal(shop_trade.TradeRefused("only 2 cannons left"))
    assert out == {"success": False, "message": "only 2 cannons left"}


def _trade_with(direction, held_before):
    """Run _shop_trade with bbsengine6 trade and the coin leg faked. Returns the player's held count after the trade
    and the deltas the player's items received."""
    from unittest.mock import patch

    deltas = []

    class FakeItems:
        def __init__(self, moniker, item, **kwargs):
            self.value = held_before

        def lock(self, conn):
            return None

        def check(self, conn, delta):
            return None

        def apply(self, conn, delta):
            deltas.append(delta)
            self.value += delta

    def fake_trade(conn, shop_name, item, count, confirmed_unit, coin_leg, **kwargs):
        coin_leg(count * confirmed_unit, direction)
        return {"success": True, "message": "ok", "unit": confirmed_unit, "total": count * confirmed_unit}

    conn = MagicMock()
    with patch.object(shop.database, "connect") as connect, \
            patch.object(trade_core, "PlayerResourceStock", FakeItems), \
            patch.object(shop.building_service, "shop_consistency_error", return_value=None), \
            patch.object(shop.building_service, "bank_account", return_value="ironworks_bank"), \
            patch.object(shop.ironworks_seed, "fee_percent", return_value=0), \
            patch("bbsengine6.shop.trade.buy", side_effect=fake_trade), \
            patch("bbsengine6.shop.trade.sell", side_effect=fake_trade), \
            patch("empyre.trade_core.transact", return_value={"success": True, "message": "ok"}), \
            patch.object(trade_core, "sync_player_coins", return_value=100):
        connect.return_value.__enter__.return_value = conn
        shop._trade(MagicMock(), "p", "cannons", 2, direction, 10, pool=None)
    return deltas


def test_a_buy_gives_the_player_the_items():
    """A buy must increase the player's items. Without the caller applying them, the player pays and gets nothing."""
    deltas = _trade_with("buy", held_before=0)
    assert deltas == [2], f"a buy of 2 must add 2 to the player's items, got {deltas}"


def test_a_sell_takes_the_items_from_the_player():
    deltas = _trade_with("sell", held_before=5)
    assert deltas == [-2], f"a sell of 2 must remove 2 from the player's items, got {deltas}"


def test_the_coin_leg_stock_adapter_moves_nothing():
    """trade_core also moves stock. Inside the coin leg the stock adapter must do nothing, so the stock moves once."""
    adapter = trade_core.NoStock()
    conn = MagicMock()
    adapter.lock(conn)
    assert adapter.check(conn, 5) is None
    adapter.apply(conn, 5)
    conn.cursor.assert_not_called()


def test_shared_shop_trade_moves_player_stock_and_runs_one_core_coin_leg():
    class FakeStock:
        value = 4

        def check(self, conn, delta):
            assert delta == 2
            return None

        def apply(self, conn, delta):
            self.value += delta

    conn = MagicMock()
    args = MagicMock()
    stock = FakeStock()
    core_transact = MagicMock(return_value={"success": True})
    sync_coins = MagicMock(return_value=90)

    def fake_shop_trade(conn, shop_name, item, count, confirmed_unit, coin_leg, **kwargs):
        assert shop_name == "ironworks"
        assert coin_leg(count * confirmed_unit, "buy")["success"] is True
        return {"success": True, "message": "bought", "unit": confirmed_unit,
                "total": count * confirmed_unit}

    with patch.object(shop_trade, "buy", side_effect=fake_shop_trade), \
            patch.object(trade_core, "transact", core_transact), \
            patch.object(trade_core, "sync_player_coins", sync_coins):
        result = trade_core.transact_shop_trade(
            conn,
            args,
            shopmoniker="ironworks",
            moniker="player",
            item="cannons",
            count=2,
            direction="buy",
            confirmed_unit=10,
            counterparty="ironworks_bank",
            fee_percent=0,
            stock=stock,
        )

    assert stock.value == 6
    core_transact.assert_called_once()
    assert isinstance(core_transact.call_args.kwargs["stock"], trade_core.NoStock)
    sync_coins.assert_called_once_with(conn, args, "player")
    assert result == {
        "success": True,
        "message": "bought",
        "item": "cannons",
        "direction": "buy",
        "count": 2,
        "holding": 6,
        "coins": 90,
        "unit": 10,
        "total": 20,
    }


def test_shared_shop_trade_preserves_bank_refusal_metadata():
    class FakeStock:
        value = 4

        def check(self, conn, delta):
            return None

        def apply(self, conn, delta):
            self.value += delta

    def fake_shop_trade(conn, shop_name, item, count, confirmed_unit, coin_leg, **kwargs):
        result = coin_leg(count * confirmed_unit, "sell")
        if not result["success"]:
            raise shop_trade.TradeRefused(result["message"])

    conn = MagicMock()
    with patch.object(shop_trade, "sell", side_effect=fake_shop_trade), \
            patch.object(trade_core, "transact",
                         return_value={"success": False, "message": "frozen", "bank": True}):
        with pytest.raises(shop_trade.TradeRefused) as exc_info:
            trade_core.transact_shop_trade(
                conn,
                MagicMock(),
                shopmoniker="ironworks",
                moniker="player",
                item="cannons",
                count=1,
                direction="sell",
                confirmed_unit=5,
                counterparty="ironworks_bank",
                fee_percent=0,
                stock=FakeStock(),
            )

    assert str(exc_info.value) == "frozen"
    assert exc_info.value.bank is True


def test_object_resource_stock_keeps_the_legacy_loaded_player_behavior():
    from types import SimpleNamespace

    player = SimpleNamespace(cannons=4)
    stock = trade_core.ObjectResourceStock(player, "cannons")
    assert stock.lock(None) is None
    assert stock.check(None, -5) == "you only have 4 to sell"
    assert stock.check(None, -2) is None
    stock.apply(None, 3)
    assert player.cannons == 7
