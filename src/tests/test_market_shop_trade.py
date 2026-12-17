"""Market trades use shared shop stock and BankService, with scaled quotes."""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from bbsengine6 import bank, database
from bbsengine6.shop.items import ensure_items

from empyre.market import transaction as market_transaction
from tests.helpers import ensure_test_shop_building

PLAYER = "zz_market_shop_trade_player"
MARKET = "zz_market_shop_trade"
MARKET_ACCOUNT = "zz_market_shop_trade_bank"


def _balance(args, moniker):
    return bank.BankService(args).get_balance(moniker)


def _resources(args, pool):
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return cur.fetchone()["resources"]


def _stock(args, pool, item):
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker = %s and itemmoniker = %s",
                        (MARKET, item))
            return int(cur.fetchone()["count"])


@pytest.fixture
def market_world(test_args, test_pool, monkeypatch):
    monkeypatch.setattr(market_transaction, "MARKET", MARKET)
    service = bank.BankService(test_args)
    service.account.get_or_create(PLAYER, 0)
    service.account.get_or_create(MARKET_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (MARKET,))
            cur.execute("delete from shop.__shop where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__building where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, MARKET_ACCOUNT))
            cur.execute("select count(*) as n from shop.__shop_item where moniker = 'timber'")
            timber_item_existed = cur.fetchone()["n"] > 0
        conn.commit()

    service.account.get_or_create(PLAYER, 0)
    service.account.get_or_create(MARKET_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as conn:
        ensure_test_shop_building(
            test_args, conn, MARKET, MARKET_ACCOUNT,
            kind="market", building_location="town", route_location="town", modulepath="market.main",
        )
        ensure_items(test_args, conn, MARKET, {
            "timber": {"price": 25, "buyprice": 12, "stock": 10},
        })
        with database.cursor(conn) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s)",
                        (PLAYER, json.dumps({"timber": {"value": 50}, "land": {"value": 100}})))
            cur.execute("update bank.__account set balance = 1000, currency = 'coins' where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 1000, currency = 'coins' where moniker = %s",
                        (MARKET_ACCOUNT,))
            cur.execute("update shop.__shop_storage set count = 10 where shopmoniker = %s and itemmoniker = 'timber'",
                        (MARKET,))
            cur.execute("select id from bank.__account where moniker = %s", (PLAYER,))
            player_account_id = cur.fetchone()["id"]
            cur.execute("select id from bank.__account where moniker = %s", (MARKET_ACCOUNT,))
            shop_account_id = cur.fetchone()["id"]
            cur.execute("select max(id) as id from bank.__transaction")
            last_transaction_id = cur.fetchone()["id"] or 0
        conn.commit()

    state = SimpleNamespace(account=MARKET_ACCOUNT, last_transaction_id=last_transaction_id,
                            player_account_id=player_account_id, shop_account_id=shop_account_id,
                            timber_item_existed=timber_item_existed)
    yield state

    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("delete from bank.__transaction where id > %s and shopmoniker = %s "
                        "and accountid in (%s, %s)",
                        (state.last_transaction_id, MARKET, state.player_account_id, state.shop_account_id))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from shop.__shop where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__building where moniker = %s", (MARKET,))
            if not state.timber_item_existed:
                cur.execute("delete from shop.__shop_item where moniker = 'timber'")
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, MARKET_ACCOUNT))
        conn.commit()


def _trade(test_args, market_world, *, item="timber", count=2, direction="buy", confirmed_unit=26,
           base_price=25, divisor=50):
    return market_transaction.transact(
        test_args,
        SimpleNamespace(moniker=PLAYER),
        item,
        count,
        direction,
        confirmed_unit,
        base_price=base_price,
        divisor=divisor,
    )


@pytest.mark.parametrize("direction,action_name", [("buy", "buy"), ("sell", "sell")])
def test_market_passes_the_shared_shop_trade_action(direction, action_name):
    args = SimpleNamespace(trade_fee=0)
    player = SimpleNamespace(moniker="market_trade_test")
    conn = MagicMock()
    with patch.object(market_transaction.database, "connect") as connect, \
            patch.object(market_transaction.trade_core, "PlayerResourceStock") as player_stock, \
            patch.object(market_transaction.building_service, "shop_consistency_error", return_value=None), \
            patch.object(market_transaction.building_service, "bank_account", return_value="market_bank"), \
            patch.object(market_transaction.trade_config, "fee_percent", return_value=None), \
            patch.object(market_transaction.trade_core, "transact_shop_trade", return_value={"success": True}) as core_trade:
        connect.return_value.__enter__.return_value = conn
        player_stock.return_value.value = 50
        result = market_transaction.transact(
            args,
            player,
            "timber",
            1,
            direction,
            25,
            base_price=25,
            divisor=50,
        )

    expected_action = getattr(market_transaction.shop_trade, action_name)
    assert core_trade.call_args.kwargs["shop_action"] is expected_action
    player_stock.return_value.lock.assert_called_once_with(conn)
    assert result == {"success": True, "message": f"{direction} 1 timber", "holding": 50}


@pytest.mark.parametrize("direction,action_name", [("buy", "buy"), ("sell", "sell")])
def test_realtor_offer_uses_shop_trade_with_its_scaled_quote(direction, action_name):
    args = SimpleNamespace(trade_fee=0)
    player = SimpleNamespace(moniker=PLAYER)
    conn = MagicMock()
    with patch.object(market_transaction.database, "connect") as connect, \
            patch.object(market_transaction.trade_core, "PlayerResourceStock") as player_stock, \
            patch.object(market_transaction.building_service, "shop_consistency_error", return_value=None), \
            patch.object(market_transaction.building_service, "bank_account", return_value=MARKET_ACCOUNT), \
            patch.object(market_transaction.trade_config, "fee_percent", return_value=None), \
            patch.object(market_transaction.trade_core, "transact_shop_trade", return_value={"success": True}) as core_trade:
        connect.return_value.__enter__.return_value = conn
        player_stock.return_value.value = 10
        market_transaction.transact(
            args,
            player,
            "foundries",
            1,
            direction,
            2005,
            base_price=2000,
            divisor=2,
        )

    call = core_trade.call_args.kwargs
    assert call["shop_action"] is getattr(market_transaction.shop_trade, action_name)
    assert call["price_resolver"](conn, MARKET, "foundries", direction) == 2005


def test_a_market_buy_moves_shared_stock_player_items_and_both_bank_legs(market_world, test_args, test_pool):
    result = _trade(test_args, market_world)
    assert result["success"] is True
    assert _stock(test_args, test_pool, "timber") == 8
    assert _resources(test_args, test_pool)["timber"]["value"] == 52
    assert _balance(test_args, PLAYER) == 1000 - 52
    assert _resources(test_args, test_pool)["coins"]["value"] == _balance(test_args, PLAYER)
    assert _balance(test_args, market_world.account) == 1000 + 52
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select transactiontype, shopmoniker from bank.__transaction "
                        "where id > %s and shopmoniker = %s", (market_world.last_transaction_id, MARKET))
            rows = cur.fetchall()
    assert {row["transactiontype"] for row in rows} == {"shop_purchase", "shop_sale"}
    assert all(row["shopmoniker"] == MARKET for row in rows)


def test_a_market_sell_uses_buyback_stock_and_bank_flow(market_world, test_args, test_pool):
    result = _trade(test_args, market_world, direction="sell")
    assert result["success"] is True
    assert _stock(test_args, test_pool, "timber") == 12
    assert _resources(test_args, test_pool)["timber"]["value"] == 48
    assert _balance(test_args, PLAYER) == 1000 + 52
    assert _resources(test_args, test_pool)["coins"]["value"] == _balance(test_args, PLAYER)
    assert _balance(test_args, market_world.account) == 1000 - 52


def test_a_stale_scaled_quote_is_refused_before_anything_moves(market_world, test_args, test_pool):
    result = _trade(test_args, market_world, confirmed_unit=25)
    assert result["success"] is False
    assert result["price_changed"] is True
    assert result["unit"] == 26
    assert _stock(test_args, test_pool, "timber") == 10
    assert _resources(test_args, test_pool)["timber"]["value"] == 50
    assert _balance(test_args, PLAYER) == 1000
    assert _balance(test_args, market_world.account) == 1000


def test_a_player_cannot_sell_more_than_their_holding(market_world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps({"timber": {"value": 1}}), PLAYER))
        conn.commit()
    result = _trade(test_args, market_world, direction="sell", count=2, confirmed_unit=25)
    assert result["success"] is False
    assert "only have 1 timber" in result["message"]
    assert _stock(test_args, test_pool, "timber") == 10
    assert _balance(test_args, PLAYER) == 1000
    assert _balance(test_args, market_world.account) == 1000


def test_a_market_without_float_cannot_buy_from_a_player(market_world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (market_world.account,))
        conn.commit()
    result = _trade(test_args, market_world, direction="sell")
    assert result["success"] is False
    assert result.get("bank") is True
    assert _stock(test_args, test_pool, "timber") == 10
    assert _resources(test_args, test_pool)["timber"]["value"] == 50
    assert _balance(test_args, PLAYER) == 1000
    assert _balance(test_args, market_world.account) == 0


def test_a_market_buy_refuses_when_the_shared_shop_stock_is_short(market_world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("update shop.__shop_storage set count = 1 where shopmoniker = %s and itemmoniker = 'timber'",
                        (MARKET,))
        conn.commit()
    result = _trade(test_args, market_world)
    assert result["success"] is False
    assert "only 1 timber" in result["message"]
    assert _stock(test_args, test_pool, "timber") == 1
    assert _resources(test_args, test_pool)["timber"]["value"] == 50
    assert _balance(test_args, PLAYER) == 1000
    assert _balance(test_args, market_world.account) == 1000


def test_market_trades_apply_the_configured_bank_fee(market_world, test_args, test_pool, monkeypatch):
    monkeypatch.setattr(market_transaction.trade_config, "fee_percent", lambda: 10)
    result = _trade(test_args, market_world)
    assert result["success"] is True
    assert _balance(test_args, PLAYER) == 1000 - 47
    assert _balance(test_args, market_world.account) == 1000 + 47


def test_land_uses_the_bank_path_without_a_shop_stock_row(market_world, test_args, test_pool):
    result = _trade(test_args, market_world, item="land", count=2, direction="buy",
                    confirmed_unit=16, base_price=15, divisor=100)
    assert result["success"] is True
    assert _resources(test_args, test_pool)["land"]["value"] == 102
    assert _balance(test_args, PLAYER) == 1000 - 32
    assert _resources(test_args, test_pool)["coins"]["value"] == _balance(test_args, PLAYER)
    assert _balance(test_args, market_world.account) == 1000 + 32
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select count(*) as n from shop.__shop_storage where shopmoniker = %s and itemmoniker = 'land'",
                        (MARKET,))
            assert cur.fetchone()["n"] == 0
