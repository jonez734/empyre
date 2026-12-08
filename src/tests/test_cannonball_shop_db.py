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


def test_a_purchase_charges_the_coins_and_adds_the_balls(world, test_args, test_pool):
    give_coins(test_args, 50)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is True
    assert player_balls(test_args, test_pool) == 10
    assert coins_of(test_args) == 30


def test_a_purchase_without_enough_coins_changes_nothing(world, test_args, test_pool):
    give_coins(test_args, 5)
    result = dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    assert result["success"] is False
    assert player_balls(test_args, test_pool) == 0
    assert coins_of(test_args) == 5


def test_an_install_moves_balls_from_the_player_into_the_fort(world, test_args, test_pool):
    give_coins(test_args, 50)
    dbshop.buy_balls(test_args, PLAYER, count=10, price=2, pool=test_pool)
    result = dbshop.install_balls(test_args, PLAYER, ISLAND, FORT, amount=6, cap=50, pool=test_pool)
    assert result["success"] is True
    assert player_balls(test_args, test_pool) == 4
    assert fort_balls(test_args, test_pool) == 6


def test_an_install_of_a_fort_on_another_island_is_refused(world, test_args, test_pool):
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


def test_buying_cannons_charges_the_coins_and_adds_the_cannons(world, test_args, test_pool):
    give_coins(test_args, 200)
    result = dbshop.buy_cannons(test_args, PLAYER, count=3, price=50, pool=test_pool)
    assert result["success"] is True
    assert cannons_of(test_args, test_pool) == 3
    assert coins_of(test_args) == 50


def test_buying_cannons_without_enough_coins_changes_nothing(world, test_args, test_pool):
    give_coins(test_args, 40)
    result = dbshop.buy_cannons(test_args, PLAYER, count=1, price=50, pool=test_pool)
    assert result["success"] is False
    assert cannons_of(test_args, test_pool) == 0
    assert coins_of(test_args) == 40
