"""Generic Iron Works purchases, sales, and restock: any open item, priced from its row in shop.__shop_item.

Runs against zoid6test. The item is read from the database; the caller names only the item and the count. Order: stock
check, bank charge or credit, stock update, refund if a credit fails.
"""

import json

import pytest

from bbsengine6 import bank, database
from tests.helpers import ensure_test_shop_building
from empyre.town.ironworks import service as shop

PLAYER = "zz_gen_p"
SHOP_NAME = "zz_gen_shop"
SHOP_ACCOUNT = "zz_gen_shop_bank"
CANNONS = "zz_gen_cannons"
CANNONBALLS = "zz_gen_cannonballs"


@pytest.fixture
def world(test_args, test_pool, monkeypatch):
    monkeypatch.setattr(shop, "SHOP", SHOP_NAME)
    service = bank.BankService(test_args)
    service.account.get_or_create(SHOP_ACCOUNT, 0)
    service.account.get_or_create(PLAYER, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop_item where moniker in (%s, %s)", (CANNONS, CANNONBALLS))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()
    service.account.get_or_create(SHOP_ACCOUNT, 0)
    service.account.get_or_create(PLAYER, 0)
    with database.connect(test_args, pool=test_pool) as c:
        ensure_test_shop_building(test_args, c, SHOP_NAME, SHOP_ACCOUNT,
                                  kind="ironworks", building_location="town", route_location="town",
                                  modulepath="ironworks.main")
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({CANNONS: {"value": 4}, CANNONBALLS: {"value": 40}})))
            cur.execute("insert into shop.__shop_item (moniker, status, modulepath, price, buyprice) "
                        "values (%s, 'open', 'ironworks.main', 50, 25), (%s, 'open', 'ironworks.main', 2, 1)",
                        (CANNONS, CANNONBALLS))
            cur.execute("insert into shop.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                        "values (%s,%s,10,now()),(%s,%s,100,now())",
                        (SHOP_NAME, CANNONS, SHOP_NAME, CANNONBALLS))
        c.commit()
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=500, currency='coins' where moniker=%s", (PLAYER,))
            cur.execute("update bank.__account set balance=1000, currency='coins' where moniker=%s", (SHOP_ACCOUNT,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop_item where moniker in (%s, %s)", (CANNONS, CANNONBALLS))
            cur.execute("delete from empyre.__player where moniker=%s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s,%s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker=%s and itemmoniker=%s",
                        (SHOP_NAME, item))
            return int(cur.fetchone()["count"])


def held(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker=%s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(item) or {}).get("value") or 0)


def player_resource_snapshot(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker=%s", (PLAYER,))
            return (cur.fetchone()["resources"].get(item) or {}).get("value")


def coins(test_args, moniker):
    return bank.BankService(test_args).get_balance(moniker)


def test_buy_item_charges_the_row_price_not_a_passed_price(world, test_args, test_pool):
    result = shop.buy(test_args, PLAYER, CANNONS, 2, 50, pool=test_pool)
    assert result["success"] is True
    assert coins(test_args, PLAYER) == 500 - 2 * 50
    assert held(test_args, test_pool, CANNONS) == 6
    assert stock(test_args, test_pool, CANNONS) == 8
    assert player_resource_snapshot(test_args, test_pool, "coins") == coins(test_args, PLAYER)


def test_buy_item_refuses_when_the_coins_are_short_and_changes_nothing(world, test_args, test_pool):
    bank.BankService(test_args)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=10 where moniker=%s", (PLAYER,))
        c.commit()
    result = shop.buy(test_args, PLAYER, CANNONS, 1, 50, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, CANNONS) == 10
    assert held(test_args, test_pool, CANNONS) == 4


def test_buy_item_refuses_when_the_stock_is_short(world, test_args, test_pool):
    result = shop.buy(test_args, PLAYER, CANNONS, 11, 50, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, CANNONS) == 10
    assert coins(test_args, PLAYER) == 500


def test_sell_item_pays_the_row_buy_price(world, test_args, test_pool):
    result = shop.sell(test_args, PLAYER, CANNONS, 3, 25, pool=test_pool)
    assert result["success"] is True
    assert coins(test_args, PLAYER) == 500 + 3 * 25
    assert held(test_args, test_pool, CANNONS) == 1
    assert stock(test_args, test_pool, CANNONS) == 13


def test_sell_item_refuses_when_the_player_lacks_the_items(world, test_args, test_pool):
    result = shop.sell(test_args, PLAYER, CANNONS, 5, 25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, CANNONS) == 4
    assert coins(test_args, PLAYER) == 500


def test_the_trade_uses_the_shop_record_account_and_configured_fee(world, test_args, test_pool, monkeypatch):
    alternate = "zz_ironworks_test_counterparty"
    bank.BankService(test_args).account.get_or_create(alternate, 0)
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("update bank.__account set balance = 1000, currency = 'coins' where moniker = %s", (alternate,))
            cur.execute("update shop.__shop set bankaccount = %s where moniker = %s", (alternate, SHOP_NAME))
            cur.execute("update empyre.__building set bankaccount = %s where moniker = %s", (alternate, SHOP_NAME))
        conn.commit()
    monkeypatch.setattr(shop.ironworks_seed, "fee_percent", lambda: 10)

    class ActivePlayer:
        moniker = PLAYER
        coins = 500

        def setresourcevalue(self, name, value, **kwargs):
            setattr(self, name, value)

    player = ActivePlayer()
    try:
        result = shop.buy(test_args, PLAYER, CANNONS, 2, 50,
                               pool=test_pool, player=player)
        assert result["success"] is True
        assert coins(test_args, PLAYER) == 500 - 90
        assert coins(test_args, alternate) == 1000 + 90
        assert coins(test_args, SHOP_ACCOUNT) == 1000
        assert getattr(player, CANNONS) == 6
        assert player.coins == 500 - 90
    finally:
        with database.connect(test_args, pool=test_pool) as conn:
            with database.cursor(conn) as cur:
                cur.execute("update shop.__shop set bankaccount = %s where moniker = %s", (SHOP_ACCOUNT, SHOP_NAME))
                cur.execute("update empyre.__building set bankaccount = %s where moniker = %s",
                            (SHOP_ACCOUNT, SHOP_NAME))
                cur.execute("delete from bank.__transaction where shopmoniker = %s "
                            "and accountid = (select id from bank.__account where moniker = %s)",
                            (SHOP_NAME, alternate))
                cur.execute("delete from bank.__account where moniker = %s", (alternate,))
            conn.commit()


def _restock_via_shared(test_args, test_pool, item, count, sysop):
    from bbsengine6 import database
    from bbsengine6.shop import restock as shop_restock
    with database.connect(test_args, pool=test_pool) as c:
        result = shop_restock.add(c, SHOP_NAME, item, count, sysop=sysop)
        c.commit() if result["success"] else c.rollback()
    return result


def test_restock_adds_stock_for_a_sysop_and_takes_no_coins(world, test_args, test_pool):
    result = _restock_via_shared(test_args, test_pool, CANNONS, 5, sysop=True)
    assert result["success"] is True
    assert stock(test_args, test_pool, CANNONS) == 15
    assert coins(test_args, PLAYER) == 500


def test_restock_is_refused_for_a_non_sysop(world, test_args, test_pool):
    result = _restock_via_shared(test_args, test_pool, CANNONS, 5, sysop=False)
    assert result["success"] is False
    assert stock(test_args, test_pool, CANNONS) == 10


def test_an_item_that_is_not_in_the_shop_is_refused(world, test_args, test_pool):
    result = shop.buy(test_args, PLAYER, "dragons", 1, 2, pool=test_pool)
    assert result["success"] is False


def test_a_sold_out_item_refuses_the_sale(world, test_args, test_pool):
    shop.buy(test_args, PLAYER, CANNONS, 10, 50, pool=test_pool)
    assert stock(test_args, test_pool, CANNONS) == 0
    result = shop.buy(test_args, PLAYER, CANNONS, 1, 50, pool=test_pool)
    assert result["success"] is False


def test_a_refused_buy_back_does_not_take_the_players_items(world, test_args, test_pool):
    """The shop cannot pay: the player keeps the items and the shop keeps the stock."""
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=0 where moniker=%s", (SHOP_ACCOUNT,))
        c.commit()
    result = shop.sell(test_args, PLAYER, CANNONS, 2, 25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, CANNONS) == 4
    assert stock(test_args, test_pool, CANNONS) == 10
