"""The Iron Works buys and sells in one transaction through the transact core (handbook/todo/trade-05-ironworks.md).

A refused or raising bank call must leave both the shop stock (__shop_storage) and the player's items unchanged.
Runs against zoid6test with scratch rows, removed afterwards.
"""

import json
from unittest.mock import patch

import pytest

from bbsengine6 import bank, database
from empyre.town import cannonball_db as shop

PLAYER = "zz_one_p"
ITEM = "cannons"


@pytest.fixture
def shop_world(test_args, test_pool):
    bank.BankService(test_args).account.get_or_create('ironworks_bank', 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({ITEM: {"value": 2}})))
            cur.execute("insert into empyre.__shop (moniker, location, status, dateupdated, modulepath) "
                        "values ('ironworks','town','open',now(),'ironworks_screen') on conflict (moniker) do nothing")
            cur.execute("insert into shop.__shop (moniker, bankaccount, status) values ('ironworks', 'ironworks_bank', 'open') "
                        "on conflict (moniker) do nothing")
            cur.execute("update empyre.__shop_item set price = 50, buyprice = 25 where moniker = %s", (ITEM,))
            cur.execute("insert into empyre.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                        "values ('ironworks', %s, 10, now()) on conflict (shopmoniker, itemmoniker) "
                        "do update set count = 10", (ITEM,))
        c.commit()
    svc = bank.BankService(test_args)
    svc.account.get_or_create(PLAYER, 0)
    svc.account.get_or_create("ironworks_bank", 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 500 where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 1000 where moniker = 'ironworks_bank'")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__shop_storage where shopmoniker = 'ironworks'")
            cur.execute("delete from bank.__transaction where shopmoniker = 'ironworks'")
            cur.execute("delete from shop.__shop where moniker = 'ironworks'")
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, 'ironworks_bank')", (PLAYER,))
        c.commit()


def _stock(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from empyre.__shop_storage where shopmoniker='ironworks' and itemmoniker=%s", (ITEM,))
            return int(cur.fetchone()["count"])


def _held(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(ITEM) or {}).get("value") or 0)


def test_a_refused_sale_to_the_player_leaves_the_shop_stock_unchanged(shop_world, test_args, test_pool):
    real_add = bank.BankService.add_funds
    def refuse(self, moniker, amount, **kw):
        return {"success": False, "message": "frozen"}
    with patch.object(bank.BankService, "remove_funds", refuse):
        result = shop.buy_item(test_args, PLAYER, ITEM, 2, confirmed_unit=50, pool=test_pool)
    assert result["success"] is False
    assert _stock(test_args, test_pool) == 10
    assert _held(test_args, test_pool) == 2


def test_a_raising_bank_call_leaves_the_shop_stock_and_the_players_items_unchanged(shop_world, test_args, test_pool):
    def boom(self, moniker, amount, **kw):
        raise RuntimeError("bank is down")
    with patch.object(bank.BankService, "remove_funds", boom):
        with pytest.raises(RuntimeError):
            shop.buy_item(test_args, PLAYER, ITEM, 2, confirmed_unit=50, pool=test_pool)
    assert _stock(test_args, test_pool) == 10
    assert _held(test_args, test_pool) == 2


def test_a_successful_purchase_moves_stock_items_and_coins_together(shop_world, test_args, test_pool):
    result = shop.buy_item(test_args, PLAYER, ITEM, 2, confirmed_unit=50, pool=test_pool)
    assert result["success"] is True
    assert _stock(test_args, test_pool) == 8
    assert _held(test_args, test_pool) == 4
    assert bank.BankService(test_args).get_balance(PLAYER) == 500 - 100


def test_a_refused_buy_back_leaves_the_players_items_and_the_shop_stock_unchanged(shop_world, test_args, test_pool):
    def refuse(self, moniker, amount, **kw):
        return {"success": False, "message": "no"}
    with patch.object(bank.BankService, "remove_funds", refuse):
        result = shop.sell_item(test_args, PLAYER, ITEM, 1, confirmed_unit=25, pool=test_pool)
    assert result["success"] is False
    assert _held(test_args, test_pool) == 2
    assert _stock(test_args, test_pool) == 10
