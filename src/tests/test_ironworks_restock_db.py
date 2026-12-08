"""The Iron Works buys from a player at its buy price: ironworks_bank pays the player, and stock rises by the count.

Runs against zoid6test with scratch rows, removed afterwards. Coins move through the bank; stock and the player's
resources move in one transaction, after the shop's account is charged.
"""

import importlib
import json

import pytest

from bbsengine6 import bank, database

dbshop = importlib.import_module("empyre.town.cannonball_db")

SHOP_ACCOUNT = "ironworks_bank"
PLAYER = "zz_rs_p"
SHOP = "ironworks_bank"





@pytest.fixture
def restock_stock(test_args, test_pool):
    """The Iron Works holds 2 cannons and 10 cannonballs: the stock these restock tests were written against."""
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__shop (moniker, location, status, dateupdated, modulepath) "
                        "values ('ironworks', 'town', 'open', now(), 'ironworks_screen') on conflict (moniker) do nothing")
            for item in ("cannons", "cannonballs"):
                cur.execute("insert into empyre.__shop_item (moniker, location, status, dateupdated, modulepath) "
                            "values (%s, 'town', 'open', now(), 'ironworks_screen') on conflict (moniker) do nothing", (item,))
            for item, count in (("cannons", 2), ("cannonballs", 10)):
                cur.execute("insert into empyre.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                            "values ('ironworks', %s, %s, now()) on conflict (shopmoniker, itemmoniker) do update set count = excluded.count",
                            (item, count))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__shop_storage where shopmoniker = 'ironworks'")
        c.commit()


@pytest.fixture
def bank_setup(test_args, test_pool):
    """The player and the Iron Works coin account, as the tests expect: player with 500 coins, shop with none."""
    bank.BankService(test_args).account.get_or_create(PLAYER, 0)
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, '{"cannons": {"value": 6}, "cannonballs": {"value": 40}}'))
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 1000 where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker = 'ironworks' and itemmoniker = %s", (item,))
            return int(cur.fetchone()["count"])


def held(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(item) or {}).get("value") or 0)


def coins(test_args, moniker):
    return bank.BankService(test_args).get_balance(moniker)


def test_the_shop_buys_cannons_from_a_player_at_its_buy_price(restock_stock, bank_setup, test_args, test_pool):
    result = dbshop.sell_to_ironworks(test_args, PLAYER, "cannons", 3, price=25, pool=test_pool)
    assert result["success"] is True
    assert coins(test_args, PLAYER) == 75
    assert coins(test_args, SHOP) == 925
    assert held(test_args, test_pool, "cannons") == 3
    assert stock(test_args, test_pool, "cannons") == 5


def test_the_shop_buys_cannonballs_from_a_player(restock_stock, bank_setup, test_args, test_pool):
    result = dbshop.sell_to_ironworks(test_args, PLAYER, "cannonballs", 10, price=1, pool=test_pool)
    assert result["success"] is True
    assert held(test_args, test_pool, "cannonballs") == 30
    assert stock(test_args, test_pool, "cannonballs") == 20


def test_the_shop_refuses_to_buy_what_it_cannot_pay_for(restock_stock, bank_setup, test_args, test_pool):
    bank.BankService(test_args)  # shop account exists
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 10 where moniker = %s", (SHOP,))
        c.commit()
    result = dbshop.sell_to_ironworks(test_args, PLAYER, "cannons", 3, price=25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, "cannons") == 6
    assert stock(test_args, test_pool, "cannons") == 2
    assert coins(test_args, SHOP) == 10


def test_the_player_cannot_sell_more_than_they_hold(restock_stock, bank_setup, test_args, test_pool):
    result = dbshop.sell_to_ironworks(test_args, PLAYER, "cannons", 7, price=25, pool=test_pool)
    assert result["success"] is False
    assert held(test_args, test_pool, "cannons") == 6
    assert stock(test_args, test_pool, "cannons") == 2
    assert coins(test_args, PLAYER) == 0
