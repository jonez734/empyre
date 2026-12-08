"""Buying cannonballs from the town and installing them into a fort, against zoid6test with scratch rows.

A purchase charges the coins through the bank and adds the balls to the player's stock. If the bank refuses, the stock
does not change. An install moves balls from the player into one of the island's forts.
"""

import importlib
import json
from unittest.mock import patch

import pytest


from bbsengine6 import bank, database

shop = importlib.import_module("empyre.town.ironworks")
dbshop = importlib.import_module("empyre.town.cannonball_db")

PLAYER = "zz_ball_p"
ISLAND = "zz_ball_isle"
FORT = "zz_ball_isle #1"


@pytest.fixture
def world(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "insert into empyre.__player (moniker, resources) values (%s, %s) "
                "on conflict (moniker) do update set resources = excluded.resources",
                (PLAYER, json.dumps({"cannonballs": {"value": 0}})),
            )
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status) "
                "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set "
                "playermoniker = excluded.playermoniker",
                (ISLAND, PLAYER, json.dumps({})),
            )
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute(
                "insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                (FORT, ISLAND, json.dumps({"cannons": {"value": 3}, "cannonballs": {"value": 0}})),
            )
        c.commit()
    svc = bank.BankService(test_args)
    svc.account.get_or_create(PLAYER, 0)
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__island where moniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker = %s", (PLAYER,))
        c.commit()


SHOP = "ironworks_bank"


def shop_balance(test_args):
    return bank.BankService(test_args).get_balance(SHOP)


@pytest.fixture
def shop_account(test_args, test_pool):
    """The Iron Works account, created as the install creates it (zero balance), and removed afterwards."""
    bank.BankService(test_args).account.get_or_create(SHOP, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (SHOP,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__account where moniker = %s", (SHOP,))
        c.commit()


def _seed_stock(test_args, test_pool, cannons, cannonballs):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            for item in ("cannons", "cannonballs"):
                cur.execute("insert into empyre.__shop_item (moniker, location, status, dateupdated, modulepath) "
                            "values (%s, 'town', 'open', now(), 'ironworks_screen') on conflict (moniker) do nothing", (item,))
            cur.execute("insert into empyre.__shop (moniker, location, status, dateupdated, modulepath) "
                        "values ('ironworks', 'town', 'open', now(), 'ironworks_screen') on conflict (moniker) do nothing")
            for item, count in (("cannons", cannons), ("cannonballs", cannonballs)):
                cur.execute("insert into empyre.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                            "values ('ironworks', %s, %s, now()) on conflict (shopmoniker, itemmoniker) do update set count = excluded.count",
                            (item, count))
        c.commit()


def _clear_stock(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__shop_storage where shopmoniker = 'ironworks'")
        c.commit()


@pytest.fixture
def stocked(test_args, test_pool):
    """The Iron Works stock, seeded in the shop storage, so a sale has stock to take."""
    from empyre.town import ironworks as _ironworks  # noqa: F401  (the shop rules this file exercises)
    _seed_stock(test_args, test_pool, cannons=100, cannonballs=1000)
    yield
    _clear_stock(test_args, test_pool)


def player_balls(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int(cur.fetchone()["resources"]["cannonballs"]["value"])


def fort_balls(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__fort where moniker = %s", (FORT,))
            return int((cur.fetchone()["resources"].get("cannonballs") or {}).get("value") or 0)


def give_coins(test_args, amount):
    """Set the player's bank balance for the test (the account is created by the fixture)."""
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = %s where moniker = %s", (amount, PLAYER))
        c.commit()


def coins_of(test_args):
    return bank.BankService(test_args).get_balance(PLAYER)


def test_a_purchase_charges_the_coins_and_adds_the_balls(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 50)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is True
    assert player_balls(test_args, test_pool) == 10
    assert coins_of(test_args) == 30


def test_a_purchase_without_enough_coins_changes_nothing(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 5)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is False
    assert player_balls(test_args, test_pool) == 0
    assert coins_of(test_args) == 5


def test_an_install_moves_balls_from_the_player_into_the_fort(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 50)
    dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    result = dbshop.install_balls(test_args, PLAYER, ISLAND, FORT, amount=6, cap=50, pool=test_pool)
    assert result["success"] is True
    assert player_balls(test_args, test_pool) == 4
    assert fort_balls(test_args, test_pool) == 6


def test_an_install_of_a_fort_on_another_island_is_refused(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 50)
    dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    result = dbshop.install_balls(test_args, PLAYER, "zz_not_this_island", FORT, amount=6, cap=50, pool=test_pool)
    assert result["success"] is False
    assert fort_balls(test_args, test_pool) == 0
    assert player_balls(test_args, test_pool) == 10


def cannons_of(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int((cur.fetchone()["resources"].get("cannons") or {}).get("value") or 0)


def test_buying_cannons_charges_the_coins_and_adds_the_cannons(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 200)
    result = dbshop.buy_cannons(test_args, PLAYER, count=3, price=50, pool=test_pool)
    assert result["success"] is True
    assert cannons_of(test_args, test_pool) == 3
    assert coins_of(test_args) == 50


def test_buying_cannons_without_enough_coins_changes_nothing(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 40)
    result = dbshop.buy_cannons(test_args, PLAYER, count=1, price=50, pool=test_pool)
    assert result["success"] is False
    assert cannons_of(test_args, test_pool) == 0
    assert coins_of(test_args) == 40


def test_a_cannonball_purchase_credits_the_iron_works(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 50)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is True
    assert shop_balance(test_args) == 20


def test_a_cannon_purchase_credits_the_iron_works(world, shop_account, stocked, test_args, test_pool):
    give_coins(test_args, 200)
    result = dbshop.buy_cannons(test_args, PLAYER, count=3, price=50, pool=test_pool)
    assert result["success"] is True
    assert shop_balance(test_args) == 150


def test_no_iron_works_account_refuses_the_sale_and_takes_no_coins(world, stocked, test_args, test_pool):
    give_coins(test_args, 50)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is False
    assert coins_of(test_args) == 50
    assert player_balls(test_args, test_pool) == 0


def test_a_failed_credit_returns_the_coins_to_the_player(world, shop_account, stocked, test_args, test_pool):
    """If the Iron Works cannot take the coins after the debit, the player is refunded and no stock changes."""
    give_coins(test_args, 50)
    real_add = bank.BankService.add_funds

    def refuse_shop_credit(self, moniker, amount, *a, **k):
        if moniker == SHOP:
            return {"success": False, "message": "shop credit refused"}
        return real_add(self, moniker, amount, *a, **k)

    with patch.object(bank.BankService, "add_funds", refuse_shop_credit):
        result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is False
    assert coins_of(test_args) == 50
    assert player_balls(test_args, test_pool) == 0
    assert shop_balance(test_args) == 0
