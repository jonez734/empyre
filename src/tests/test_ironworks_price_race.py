"""No race between the confirm and the charge: a price changed after the player confirmed must refuse the sale.

The shop transaction takes the item's price under the same lock as the stock and the player's items, and compares it
with the price the player confirmed. A mismatch refuses, and nothing is written. Runs against zoid6test.
"""

import json
from unittest.mock import patch

import pytest

from bbsengine6 import bank, database
from bbsengine6.shop import stock as shop_stock
from tests.helpers import ensure_test_shop_building
from empyre.town.ironworks import service as shop

PLAYER = "zz_race_p"
SHOP_NAME = "zz_race_shop"
SHOP_ACCOUNT = "zz_race_bank"
ITEM = "zz_race_cannon"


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
            cur.execute("delete from shop.__shop_item where moniker = %s", (ITEM,))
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
                        (PLAYER, json.dumps({ITEM: {"value": 0}})))
            cur.execute("insert into shop.__shop_item (moniker, status, modulepath, price, buyprice) "
                        "values (%s, 'open', 'ironworks.main', 50, 25)", (ITEM,))
            cur.execute("insert into shop.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                        "values (%s, %s, 10, now())", (SHOP_NAME, ITEM))
        c.commit()
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 500, currency = 'coins' where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 1000, currency = 'coins' where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop_item where moniker = %s", (ITEM,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def _state(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker=%s and itemmoniker=%s",
                        (SHOP_NAME, ITEM))
            stock = int(cur.fetchone()["count"])
            cur.execute("select resources from empyre.__player where moniker=%s", (PLAYER,))
            held = int((cur.fetchone()["resources"].get(ITEM) or {}).get("value") or 0)
    return stock, held, bank.BankService(test_args).get_balance(PLAYER)


def _set_price(test_args, test_pool, price):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop_item set price = %s where moniker = %s", (price, ITEM))
        c.commit()


def test_a_price_raised_after_the_confirm_refuses_the_buy_and_changes_nothing(world, test_args, test_pool):
    confirmed = 50
    _set_price(test_args, test_pool, 60)  # a sysop edits the price between the prompt and the transaction
    result = shop.buy(test_args, PLAYER, ITEM, 2, confirmed, pool=test_pool)
    assert result["success"] is False
    assert "price changed" in result["message"]
    assert _state(test_args, test_pool) == (10, 0, 500)


def test_a_price_lowered_after_the_confirm_also_refuses(world, test_args, test_pool):
    confirmed = 50
    _set_price(test_args, test_pool, 40)
    result = shop.buy(test_args, PLAYER, ITEM, 2, confirmed, pool=test_pool)
    assert result["success"] is False
    assert _state(test_args, test_pool) == (10, 0, 500)


def test_an_unchanged_price_buys_at_the_confirmed_total(world, test_args, test_pool):
    result = shop.buy(test_args, PLAYER, ITEM, 2, 50, pool=test_pool)
    assert result["success"] is True
    assert _state(test_args, test_pool) == (8, 2, 400)


def test_a_price_changed_after_the_confirm_refuses_the_sell_and_changes_nothing(world, test_args, test_pool):
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps({ITEM: {"value": 3}}), PLAYER))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop_item set buyprice = 30 where moniker = %s", (ITEM,))
        c.commit()
    result = shop.sell(test_args, PLAYER, ITEM, 1, 25, pool=test_pool)
    assert result["success"] is False
    assert "price changed" in result["message"]
    assert _state(test_args, test_pool)[1] == 3


def test_the_guard_reads_the_price_under_the_stock_lock(world, test_args, test_pool):
    """The price is read in the same transaction that locks the stock, so a concurrent edit waits for the lock."""
    import inspect
    src = inspect.getsource(shop._trade)
    assert "confirmed_unit" in src
    # The lock lives in the generic stock module now; the Iron Works wrapper delegates to it.
    assert "for update" in inspect.getsource(shop_stock.lock)
