"""The Iron Works stock table: a sale takes stock, a depleted item is refused with no coins taken, and a sysop
restocks. Runs against zoid6test with scratch rows, removed afterwards."""

import importlib
import json
from unittest.mock import patch

import pytest

from bbsengine6 import bank, database

dbshop = importlib.import_module("empyre.town.cannonball_db")
ironworks = importlib.import_module("empyre.town.ironworks")

PLAYER = "zz_stock_p"
SHOP = "ironworks_bank"


@pytest.fixture
def shop(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "insert into empyre.__player (moniker, resources) values (%s, %s) "
                "on conflict (moniker) do update set resources = excluded.resources",
                (PLAYER, json.dumps({"cannonballs": {"value": 0}, "cannons": {"value": 0}})),
            )
            cur.execute("create table if not exists empyre.__ironworks (item text primary key, count bigint not null default 0 check (count >= 0), dateupdated timestamptz)")
            cur.execute("delete from empyre.__ironworks where item in ('cannons','cannonballs')")
            cur.execute("insert into empyre.__ironworks (item, count) values ('cannons', 4), ('cannonballs', 10)")
        c.commit()
    bank.BankService(test_args).account.get_or_create(SHOP, 0)
    bank.BankService(test_args).account.get_or_create(PLAYER, 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 500 where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (SHOP,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__ironworks where item in ('cannons','cannonballs')")
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP))
        c.commit()


def stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from empyre.__ironworks where item = %s", (item,))
            return int(cur.fetchone()["count"])


def coins(test_args):
    return bank.BankService(test_args).get_balance(PLAYER)


def test_a_sale_takes_the_stock_it_sells(shop, test_args, test_pool):
    result = dbshop.buy_balls(test_args, PLAYER, count=3, price=2, pool=test_pool)
    assert result["success"] is True
    assert stock(test_args, test_pool, "cannonballs") == 7


def test_a_sale_larger_than_stock_is_refused_and_takes_no_coins(shop, test_args, test_pool):
    result = dbshop.buy_balls(test_args, PLAYER, count=11, price=2, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannonballs") == 10
    assert coins(test_args) == 500


def test_a_sold_out_item_refuses_the_sale(shop, test_args, test_pool):
    dbshop.buy_cannons(test_args, PLAYER, count=4, price=50, pool=test_pool)
    assert stock(test_args, test_pool, "cannons") == 0
    result = dbshop.buy_cannons(test_args, PLAYER, count=1, price=50, pool=test_pool)
    assert result["success"] is False
    assert coins(test_args) == 500 - 200


def test_a_sysop_restocks_an_item(shop, test_args, test_pool):
    result = dbshop.restock(test_args, "cannons", 5, sysop=True, pool=test_pool)
    assert result["success"] is True
    assert stock(test_args, test_pool, "cannons") == 9


def test_a_non_sysop_cannot_restock(shop, test_args, test_pool):
    result = dbshop.restock(test_args, "cannons", 5, sysop=False, pool=test_pool)
    assert result["success"] is False
    assert stock(test_args, test_pool, "cannons") == 4
