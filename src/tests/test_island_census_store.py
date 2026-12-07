"""The island census against the database: history rows and serf changes, written in one transaction per play.

Runs against zoid6test with a scratch island and a scratch player moniker, removed afterwards.
"""

import importlib
import json
from unittest.mock import patch

import pytest

from bbsengine6 import database

store = importlib.import_module("empyre.census_store")

PLAYER = "zz_census_player"
ISLAND = "zz_census_island"
TURN = "2026-03-01 12:00:00+00"


@pytest.fixture
def scratch(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "insert into empyre.__player (moniker) values (%s) on conflict (moniker) do nothing", (PLAYER,)
            )
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status) "
                "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set "
                "playermoniker = excluded.playermoniker, resources = excluded.resources",
                (ISLAND, PLAYER, json.dumps({"serfs": {"value": 1200}})),
            )
        c.commit()
    yield ISLAND
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__history where subjectkey = %s", (ISLAND,))
            cur.execute("delete from empyre.__island where moniker = %s", (ISLAND,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
        c.commit()


def island_serfs(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__island where moniker = %s", (ISLAND,))
            return int(cur.fetchone()["resources"]["serfs"]["value"])


def history_rows(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "select metric, value from empyre.__history where subjectkey = %s and turnts = %s",
                (ISLAND, TURN),
            )
            return {r["metric"]: int(r["value"]) for r in cur.fetchall()}


def test_play_writes_history_rows_for_each_island_metric(scratch, test_args, test_pool):
    with patch.object(store.census, "fraction_of_one", return_value=0.0):
        store.run_island_census(test_args, PLAYER, turnts=TURN, pool=test_pool)
    rows = history_rows(test_args, test_pool)
    assert set(rows) >= {"births", "natural_deaths", "captured", "colony"}


def test_play_applies_the_island_net_to_serfs(scratch, test_args, test_pool):
    before = island_serfs(test_args, test_pool)
    with patch.object(store.census, "fraction_of_one", return_value=0.0):
        store.run_island_census(test_args, PLAYER, turnts=TURN, pool=test_pool)
    after = island_serfs(test_args, test_pool)
    rows = history_rows(test_args, test_pool)
    assert after == before + rows["births"] - rows["natural_deaths"]


def test_rerunning_the_same_play_does_not_apply_twice(scratch, test_args, test_pool):
    with patch.object(store.census, "fraction_of_one", return_value=0.0):
        store.run_island_census(test_args, PLAYER, turnts=TURN, pool=test_pool)
        once = island_serfs(test_args, test_pool)
        store.run_island_census(test_args, PLAYER, turnts=TURN, pool=test_pool)
    assert island_serfs(test_args, test_pool) == once


def test_a_failed_history_write_rolls_back_the_serf_change(scratch, test_args, test_pool):
    before = island_serfs(test_args, test_pool)
    with patch.object(store.census, "fraction_of_one", return_value=0.0):
        with patch.object(store, "_write_history", side_effect=RuntimeError("boom")):
            with pytest.raises(RuntimeError):
                store.run_island_census(test_args, PLAYER, turnts=TURN, pool=test_pool)
    assert island_serfs(test_args, test_pool) == before
    assert history_rows(test_args, test_pool) == {}


def test_a_player_with_no_islands_writes_nothing(test_args, test_pool):
    result = store.run_island_census(test_args, "zz_nobody_here", turnts=TURN, pool=test_pool)
    assert result == []


def test_a_failed_player_write_rolls_back_the_island_history_and_serfs(scratch, test_args, test_pool):
    """The mainland serf write shares the play's transaction: if it fails, the island writes are rolled back too."""
    before = island_serfs(test_args, test_pool)
    failing_player = type("P", (), {})()

    def boom(conn):
        raise RuntimeError("player write failed")

    with patch.object(store.census, "fraction_of_one", return_value=0.0):
        with pytest.raises(RuntimeError):
            store.run_island_census(
                test_args, PLAYER, turnts=TURN, pool=test_pool, before_commit=boom
            )
    assert island_serfs(test_args, test_pool) == before
    assert history_rows(test_args, test_pool) == {}
