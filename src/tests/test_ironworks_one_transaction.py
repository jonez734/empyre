"""The Iron Works buys and sells in one transaction through the transact core (handbook/todo/trade-05-ironworks.md).

A refused or raising bank call must leave both the shop stock (__shop_storage) and the player's items unchanged.
Runs against zoid6test with scratch rows, removed afterwards.
"""

import json
from unittest.mock import patch

import pytest

from bbsengine6 import bank, database
from tests.helpers import ensure_test_shop_building
from empyre.town.ironworks import service as shop

PLAYER = "zz_one_p"
SHOP_NAME = "zz_one_shop"
SHOP_ACCOUNT = "zz_one_shop_bank"
ITEM = "zz_one_cannon"


@pytest.fixture
def shop_world(test_args, test_pool, monkeypatch):
    monkeypatch.setattr(shop, "SHOP", SHOP_NAME)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from shop.__shop_item where moniker = %s", (ITEM,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()
    service = bank.BankService(test_args)
    service.account.get_or_create(SHOP_ACCOUNT, 0)
    service.account.get_or_create(PLAYER, 0)
    with database.connect(test_args, pool=test_pool) as c:
        ensure_test_shop_building(test_args, c, SHOP_NAME, SHOP_ACCOUNT,
                                  kind="ironworks", building_location="town", route_location="town",
                                  modulepath="ironworks.main")
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({ITEM: {"value": 2}})))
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


def _stock(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker=%s and itemmoniker=%s",
                        (SHOP_NAME, ITEM))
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
        result = shop.buy(test_args, PLAYER, ITEM, 2, 50, pool=test_pool)
    assert result["success"] is False
    assert _stock(test_args, test_pool) == 10
    assert _held(test_args, test_pool) == 2


def test_a_raising_bank_call_leaves_the_shop_stock_and_the_players_items_unchanged(shop_world, test_args, test_pool):
    def boom(self, moniker, amount, **kw):
        raise RuntimeError("bank is down")
    with patch.object(bank.BankService, "remove_funds", boom):
        with pytest.raises(RuntimeError):
            shop.buy(test_args, PLAYER, ITEM, 2, 50, pool=test_pool)
    assert _stock(test_args, test_pool) == 10
    assert _held(test_args, test_pool) == 2


def test_a_successful_purchase_moves_stock_items_and_coins_together(shop_world, test_args, test_pool):
    result = shop.buy(test_args, PLAYER, ITEM, 2, 50, pool=test_pool)
    assert result["success"] is True
    assert _stock(test_args, test_pool) == 8
    assert _held(test_args, test_pool) == 4
    assert bank.BankService(test_args).get_balance(PLAYER) == 500 - 100


def test_a_refused_buy_back_leaves_the_players_items_and_the_shop_stock_unchanged(shop_world, test_args, test_pool):
    def refuse(self, moniker, amount, **kw):
        return {"success": False, "message": "no"}
    with patch.object(bank.BankService, "remove_funds", refuse):
        result = shop.sell(test_args, PLAYER, ITEM, 1, 25, pool=test_pool)
    assert result["success"] is False
    assert _held(test_args, test_pool) == 2
    assert _stock(test_args, test_pool) == 10
