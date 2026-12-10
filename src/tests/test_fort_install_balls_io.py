"""fort.lib.install_balls: the database side of moving cannonballs from a player into a fort on the same island.

Runs against zoid6test with scratch rows, removed afterwards. Both rows change in one transaction or neither does.
"""

import json

import pytest

from bbsengine6 import database
from empyre.fort import lib as fortlib

PLAYER = "zz_fio_p"
ISLAND = "zz_fio_isle"
FORT = "zz_fio_isle #1"


def _rows(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            p = cur.fetchone()["resources"]
            cur.execute("select resources from empyre.__fort where moniker = %s", (FORT,))
            f = cur.fetchone()["resources"]
    return int((p.get("cannonballs") or {}).get("value") or 0), int((f.get("cannonballs") or {}).get("value") or 0)


@pytest.fixture
def world(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({"cannonballs": {"value": 30}, "cannons": {"value": 0}})))
            cur.execute("insert into empyre.__island (moniker, playermoniker, resources, status) "
                        "values (%s, %s, %s, 'claimed') on conflict (moniker) do nothing", (ISLAND, PLAYER, json.dumps({})))
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute("insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                        (FORT, ISLAND, json.dumps({"cannons": {"value": 4}, "cannonballs": {"value": 5}})))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__island where moniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
        c.commit()


def test_a_valid_install_moves_the_balls_on_both_sides(world, test_args, test_pool):
    result = fortlib.install_balls(test_args, PLAYER, ISLAND, FORT, 10, pool=test_pool)
    assert result["success"] is True
    assert _rows(test_args, test_pool) == (20, 15)


def test_a_fort_not_on_the_island_is_refused_and_nothing_changes(world, test_args, test_pool):
    result = fortlib.install_balls(test_args, PLAYER, "zz_other_isle", FORT, 5, pool=test_pool)
    assert result["success"] is False
    assert _rows(test_args, test_pool) == (30, 5)


def test_more_than_the_player_holds_is_refused_and_nothing_changes(world, test_args, test_pool):
    result = fortlib.install_balls(test_args, PLAYER, ISLAND, FORT, 999, pool=test_pool)
    assert result["success"] is False
    assert _rows(test_args, test_pool) == (30, 5)


def test_past_the_cap_is_refused_and_nothing_changes(world, test_args, test_pool):
    # 4 cannons give a cap of 40; 5 held plus 36 is 41, past the cap.
    result = fortlib.install_balls(test_args, PLAYER, ISLAND, FORT, 36, pool=test_pool)
    assert result["success"] is False
    assert _rows(test_args, test_pool) == (30, 5)


def test_an_install_that_fills_the_cap_exactly_is_allowed(world, test_args, test_pool):
    # The fort holds 5; a 4-cannon fort's cap is 40. Installing 35 lands exactly on the cap, which must be allowed.
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps({"cannonballs": {"value": 40}}), PLAYER))
        c.commit()
    result = fortlib.install_balls(test_args, PLAYER, ISLAND, FORT, 35, pool=test_pool)
    assert result["success"] is True
    assert _rows(test_args, test_pool) == (5, 40)
