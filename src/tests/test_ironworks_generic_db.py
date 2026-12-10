"""Generic Iron Works purchases, sales, and restock: any open item, priced from its row in shop.__shop_item.

Runs against zoid6test. The item is read from the database; the caller names only the item and the count. Order: stock
check, bank charge or credit, stock update, refund if a credit fails.
"""

import json

import pytest

from bbsengine6 import bank, database
from empyre.town.ironworks import cannonball_db as shop

PLAYER = "zz_gen_p"
SHOP_ACCOUNT = "ironworks_bank"


@pytest.fixture
def world(test_args, test_pool):
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({"cannons": {"value": 4}, "cannonballs": {"value": 40}})))
            cur.execute("insert into empyre.__shop (moniker, location, status, dateupdated, modulepath) "
                        "values ('ironworks','town','open',now(),'ironworks.main') on conflict (moniker) do nothing")
            cur.execute("insert into shop.__shop (moniker, bankaccount, status) values ('ironworks', 'ironworks_bank', 'open') "
                        "on conflict (moniker) do nothing")
            cur.execute("update shop.__shop_item set price=50, buyprice=25 where moniker='cannons'")
            cur.execute("update shop.__shop_item set price=2, buyprice=1 where moniker='cannonballs'")
            cur.execute("insert into shop.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                        "values ('ironworks','cannons',10,now()),('ironworks','cannonballs',100,now()) "
                        "on conflict (shopmoniker, itemmoniker) do update set count=excluded.count")
        c.commit()
    bank.BankService(test_args).account.get_or_create(PLAYER, 0)
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=500 where moniker=%s", (PLAYER,))
            cur.execute("update bank.__account set balance=1000 where moniker=%s", (SHOP_ACCOUNT,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from shop.__shop_storage where shopmoniker='ironworks'")
            cur.execute("delete from bank.__transaction where shopmoniker = 'ironworks'")
            cur.execute("delete from shop.__shop where moniker = 'ironworks'")
            cur.execute("delete from empyre.__player where moniker=%s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s,%s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker='ironworks' and itemmoniker=%s", (item,))
            return int(cur.fetchone()["count"])


def held(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker=%s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(item) or {}).get("value") or 0)


def coins(test_args, moniker):
    return bank.BankService(test_args).get_balance(moniker)


def test_buy_item_charges_the_row_price_not_a_passed_price(world, test_args, test_pool):
    result = shop.buy_item(test_args, PLAYER, "cannons", 2, confirmed_unit=50, pool=test_pool)
    assert result["success"] is True
    assert coins(test_args, PLAYER) == 500 - 2 * 50
    assert held(test_args, test_pool, "cannons") == 6
    assert stock(test_args, test_pool, "cannons") == 8


def test_buy_item_refuses_when_the_coins_are_short_and_changes_nothing(world, test_args, test_pool):
    bank.BankService(test_args)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=10 where moniker=%s", (PLAYER,))
        c.commit()
    result = shop.buy_item(test_args, PLAYER, "cannons", 1, confirmed_unit=50, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannons") == 10
    assert held(test_args, test_pool, "cannons") == 4


def test_buy_item_refuses_when_the_stock_is_short(world, test_args, test_pool):
    result = shop.buy_item(test_args, PLAYER, "cannons", 11, confirmed_unit=50, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannons") == 10
    assert coins(test_args, PLAYER) == 500


def test_sell_item_pays_the_row_buy_price(world, test_args, test_pool):
    result = shop.sell_item(test_args, PLAYER, "cannons", 3, confirmed_unit=25, pool=test_pool)
    assert result["success"] is True
    assert coins(test_args, PLAYER) == 500 + 3 * 25
    assert held(test_args, test_pool, "cannons") == 1
    assert stock(test_args, test_pool, "cannons") == 13


def test_sell_item_refuses_when_the_player_lacks_the_items(world, test_args, test_pool):
    result = shop.sell_item(test_args, PLAYER, "cannons", 5, confirmed_unit=25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, "cannons") == 4
    assert coins(test_args, PLAYER) == 500


def _restock_via_shared(test_args, test_pool, item, count, sysop):
    from bbsengine6 import database
    from bbsengine6.shop import restock as shop_restock
    with database.connect(test_args, pool=test_pool) as c:
        result = shop_restock.add(c, "ironworks", item, count, sysop=sysop)
        c.commit() if result["success"] else c.rollback()
    return result


def test_restock_adds_stock_for_a_sysop_and_takes_no_coins(world, test_args, test_pool):
    result = _restock_via_shared(test_args, test_pool, "cannons", 5, sysop=True)
    assert result["success"] is True
    assert stock(test_args, test_pool, "cannons") == 15
    assert coins(test_args, PLAYER) == 500


def test_restock_is_refused_for_a_non_sysop(world, test_args, test_pool):
    result = _restock_via_shared(test_args, test_pool, "cannons", 5, sysop=False)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannons") == 10


def test_an_item_that_is_not_in_the_shop_is_refused(world, test_args, test_pool):
    result = shop.buy_item(test_args, PLAYER, "dragons", 1, confirmed_unit=2, pool=test_pool)
    assert result["success"] is False


def test_a_sold_out_item_refuses_the_sale(world, test_args, test_pool):
    shop.buy_item(test_args, PLAYER, "cannons", 10, confirmed_unit=50, pool=test_pool)
    assert stock(test_args, test_pool, "cannons") == 0
    result = shop.buy_item(test_args, PLAYER, "cannons", 1, confirmed_unit=50, pool=test_pool)
    assert result["success"] is False


def test_a_refused_buy_back_does_not_take_the_players_items(world, test_args, test_pool):
    """The shop cannot pay: the player keeps the items and the shop keeps the stock."""
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance=0 where moniker=%s", (SHOP_ACCOUNT,))
        c.commit()
    result = shop.sell_item(test_args, PLAYER, "cannons", 2, confirmed_unit=25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, "cannons") == 4
    assert stock(test_args, test_pool, "cannons") == 10
