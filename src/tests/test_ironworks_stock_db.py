"""The Iron Works stock table: a sale takes stock, a depleted item is refused with no coins taken, and a sysop
restocks. Runs against zoid6test with scratch rows, removed afterwards."""

import importlib
import json
from unittest.mock import patch

import pytest

from bbsengine6 import bank, database

dbshop = importlib.import_module("empyre.town.cannonball_db")
ironworks = importlib.import_module("empyre.town.ironworks")

SHOP_ACCOUNT = "ironworks_bank"
PLAYER = "zz_stock_p"
SHOP = "ironworks_bank"





@pytest.fixture
def bank_setup(test_args, test_pool):
    """The player and the Iron Works coin account, as the tests expect: player with 500 coins, shop with none."""
    bank.BankService(test_args).account.get_or_create(PLAYER, 0)
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources", (PLAYER, '{"cannons": {"value": 0}, "cannonballs": {"value": 0}}'))
            cur.execute("update bank.__account set balance = 500 where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (SHOP_ACCOUNT,))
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


def coins(test_args):
    return bank.BankService(test_args).get_balance(PLAYER)


def test_a_sale_takes_the_stock_it_sells(iron_works_stock, bank_setup, test_args, test_pool):
    result = dbshop.buy_balls(test_args, PLAYER, count=3, price=2, pool=test_pool)
    assert result["success"] is True
    assert stock(test_args, test_pool, "cannonballs") == 7


def test_a_sale_larger_than_stock_is_refused_and_takes_no_coins(iron_works_stock, bank_setup, test_args, test_pool):
    result = dbshop.buy_balls(test_args, PLAYER, count=11, price=2, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannonballs") == 10
    assert coins(test_args) == 500


def test_a_sold_out_item_refuses_the_sale(iron_works_stock, bank_setup, test_args, test_pool):
    dbshop.buy_cannons(test_args, PLAYER, count=4, price=50, pool=test_pool)
    assert stock(test_args, test_pool, "cannons") == 0
    result = dbshop.buy_cannons(test_args, PLAYER, count=1, price=50, pool=test_pool)
    assert result["success"] is False
    assert coins(test_args) == 500 - 200


def test_a_sysop_restocks_an_item(iron_works_stock, bank_setup, test_args, test_pool):
    result = dbshop.restock(test_args, "cannons", 5, sysop=True, pool=test_pool)
    assert result["success"] is True
    assert stock(test_args, test_pool, "cannons") == 9


def test_a_non_sysop_cannot_restock(iron_works_stock, bank_setup, test_args, test_pool):
    result = dbshop.restock(test_args, "cannons", 5, sysop=False, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannons") == 4
