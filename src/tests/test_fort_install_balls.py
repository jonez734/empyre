"""Moving cannonballs from a player into one of an island's forts (cannonball_db.install_balls).

Runs against zoid6test with scratch rows, removed afterwards. The player holds the balls directly; the purchase path is
covered by the generic tests.
"""

import json

import pytest

from bbsengine6 import database
from empyre.town import cannonball_db as shop

PLAYER = "zz_fi_p"
ISLAND = "zz_fi_isle"
FORT = "zz_fi_isle #1"


@pytest.fixture
def fort_world(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({"cannonballs": {"value": 10}})))
            cur.execute("insert into empyre.__island (moniker, playermoniker, resources, status) "
                        "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set playermoniker = excluded.playermoniker",
                        (ISLAND, PLAYER, json.dumps({})))
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute("insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                        (FORT, ISLAND, json.dumps({"cannons": {"value": 3}, "cannonballs": {"value": 0}})))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__island where moniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
        c.commit()


def balls(test_args, test_pool, moniker, table, key):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(f"select resources from empyre.{table} where moniker = %s", (moniker,))
            return int((cur.fetchone()["resources"].get("cannonballs") or {}).get("value") or 0)


def test_an_install_moves_balls_from_the_player_into_the_fort(fort_world, test_args, test_pool):
    result = shop.install_balls(test_args, PLAYER, ISLAND, FORT, amount=6, cap=50, pool=test_pool)
    assert result["success"] is True
    assert balls(test_args, test_pool, PLAYER, "__player", "cannonballs") == 4
    assert balls(test_args, test_pool, FORT, "__fort", "cannonballs") == 6


def test_an_install_into_a_fort_on_another_island_is_refused(fort_world, test_args, test_pool):
    result = shop.install_balls(test_args, PLAYER, "zz_not_this_island", FORT, amount=6, cap=50, pool=test_pool)
    assert result["success"] is False
    assert balls(test_args, test_pool, FORT, "__fort", "cannonballs") == 0
    assert balls(test_args, test_pool, PLAYER, "__player", "cannonballs") == 10
