"""The island attack's lock and commit (handbook/todo/island-attack.md).

Runs against zoid6test with scratch players, an island, and forts, removed afterwards. Covers: a win moves stock to the
attacker and removes the destroyed forts in one transaction; a loss writes the attacker's stock loss and nothing from
the island; a busy lock writes nothing; the attacker and the owner are refused when attacking their own island.
"""

import importlib
import json
from unittest.mock import patch

import pytest

from bbsengine6 import database

commit = importlib.import_module("empyre.combat.island_commit")
flow = importlib.import_module("empyre.combat.island_attack")
combat_island = importlib.import_module("empyre.combat.island")

ATT = "zz_iatk_a"
OWN = "zz_iatk_b"
ISL = "zz_iatk_isle"
FORT_1 = "zz_iatk_isle #1"
FORT_2 = "zz_iatk_isle #2"


@pytest.fixture
def world(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            for m in (ATT, OWN):
                cur.execute(
                    "insert into empyre.__player (moniker, resources) values (%s, %s) "
                    "on conflict (moniker) do update set resources = excluded.resources",
                    (m, json.dumps({"soldiers": {"value": 100}, "gold": {"value": 0}, "grain": {"value": 300}})),
                )
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status) "
                "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set "
                "playermoniker = excluded.playermoniker, resources = excluded.resources",
                (ISL, OWN, json.dumps({})),
            )
            # Forts hold the island's possessions: 900 gold split across the two forts.
            for f, gold in ((FORT_1, 400), (FORT_2, 500)):
                cur.execute(
                    "insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s) "
                    "on conflict (moniker) do update set resources = excluded.resources",
                    (f, ISL, json.dumps({"cannons": {"value": 3}, "gold": {"value": gold}})),
                )
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISL,))
            cur.execute("delete from empyre.__island where moniker = %s", (ISL,))
            cur.execute("delete from empyre.__newsentry where playermoniker in (%s, %s)", (ATT, OWN))
            cur.execute("delete from empyre.__player where moniker in (%s, %s)", (ATT, OWN))
        c.commit()


def fort_count(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from empyre.__fort where islandmoniker = %s", (ISL,))
            return int(cur.fetchone()["n"])


def island_gold(test_args, test_pool):
    """Gold still held by the island's forts (the island row holds none in the fort model)."""
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "select coalesce(sum((resources->'gold'->>'value')::int), 0) as g from empyre.__fort where islandmoniker = %s",
                (ISL,),
            )
            return int(cur.fetchone()["g"])


def attacker_gold(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (ATT,))
            return int(cur.fetchone()["resources"]["gold"]["value"])


def win_forts():
    return combat_island.FortFight(winner="attacker", forts_left_list=[], attacker_soldiers_left=50, rounds=3,
                                   cannonballs_spent=0)


def loss_forts():
    return combat_island.FortFight(winner="defender", forts_left_list=[{"moniker": FORT_1, "resources": {}}],
                                   attacker_soldiers_left=0, rounds=4, cannonballs_spent=0)


def win():
    return combat_island.Fight(winner="attacker", forts_left=0, attacker_soldiers_left=50, rounds=3)


def loss():
    return combat_island.Fight(winner="defender", forts_left=1, attacker_soldiers_left=0, rounds=4)


def test_a_win_removes_the_destroyed_forts_and_moves_the_loot(world, test_args, test_pool):
    with patch.object(combat_island, "fight_with_forts", return_value=win_forts()):
        result = commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert result["result"] == "attacker"
    assert fort_count(test_args, test_pool) == 0
    assert island_gold(test_args, test_pool) == 0
    # a win that destroys both forts takes both forts' gold (400 + 500)
    assert attacker_gold(test_args, test_pool) == 900


def test_a_loss_takes_nothing_from_the_island(world, test_args, test_pool):
    with patch.object(combat_island, "fight_with_forts", return_value=loss_forts()), patch.object(
        flow, "stock_share", side_effect=lambda stock: {k: 0 for k in stock}
    ):
        result = commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert result["result"] == "defender"
    assert island_gold(test_args, test_pool) == 900
    assert fort_count(test_args, test_pool) == 2


def test_a_busy_lock_writes_nothing_and_keeps_the_turn(world, test_args, test_pool):
    with patch.object(commit, "_lock_island", side_effect=commit.LockBusy("busy")), patch.object(
        combat_island, "fight", return_value=win()
    ):
        result = commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert result == {"result": "busy", "turn_spent": False}
    assert island_gold(test_args, test_pool) == 900
    assert fort_count(test_args, test_pool) == 2


def test_an_attack_on_your_own_island_is_refused_and_writes_nothing(world, test_args, test_pool):
    with pytest.raises(ValueError):
        commit.attack_island(test_args, OWN, ISL, pool=test_pool)
    assert island_gold(test_args, test_pool) == 900


def test_the_outcome_is_written_to_the_news_log(world, test_args, test_pool):
    with patch.object(combat_island, "fight_with_forts", return_value=win_forts()):
        commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from empyre.__newsentry where playermoniker = %s", (OWN,))
            assert int(cur.fetchone()["n"]) >= 1


def test_a_failed_write_rolls_back_the_whole_attack(world, test_args, test_pool):
    with patch.object(combat_island, "fight_with_forts", return_value=win_forts()), patch.object(
        commit, "_write_news", side_effect=RuntimeError("news failed")
    ):
        with pytest.raises(RuntimeError):
            commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert island_gold(test_args, test_pool) == 900
    assert fort_count(test_args, test_pool) == 2
    assert attacker_gold(test_args, test_pool) == 0


def test_the_island_is_locked_before_the_players_and_players_in_moniker_order(world, test_args, test_pool):
    """Every attack takes its locks in one order, so two attacks cannot deadlock."""
    order = []
    real_island = commit._lock_island
    real_player = commit._lock_player

    def spy_island(cur, islandmoniker):
        order.append(("island", islandmoniker))
        return real_island(cur, islandmoniker)

    def spy_player(cur, moniker):
        order.append(("player", moniker))
        return real_player(cur, moniker)

    with patch.object(commit, "_lock_island", side_effect=spy_island), patch.object(
        commit, "_lock_player", side_effect=spy_player
    ), patch.object(combat_island, "fight_with_forts", return_value=loss_forts()), patch.object(
        flow, "stock_share", side_effect=lambda stock: {k: 0 for k in stock}
    ):
        commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert order[0] == ("island", ISL)
    players = [m for kind, m in order if kind == "player"]
    assert players == sorted(players)


def turncount_of(test_args, test_pool, moniker):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select turncount from empyre.__player where moniker = %s", (moniker,))
            return int(cur.fetchone()["turncount"] or 0)


def set_turncount(test_args, test_pool, moniker, value):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update empyre.__player set turncount = %s where moniker = %s", (value, moniker))
        c.commit()


def test_a_won_attack_spends_one_turn(world, test_args, test_pool):
    set_turncount(test_args, test_pool, ATT, 5)
    with patch.object(combat_island, "fight_with_forts", return_value=win_forts()):
        commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert turncount_of(test_args, test_pool, ATT) == 6


def test_a_lost_attack_also_spends_one_turn(world, test_args, test_pool):
    set_turncount(test_args, test_pool, ATT, 5)
    with patch.object(combat_island, "fight_with_forts", return_value=loss_forts()), patch.object(
        flow, "stock_share", side_effect=lambda stock: {k: 0 for k in stock}
    ):
        commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert turncount_of(test_args, test_pool, ATT) == 6


def test_a_busy_attack_keeps_the_turn(world, test_args, test_pool):
    set_turncount(test_args, test_pool, ATT, 5)
    with patch.object(commit, "_lock_island", side_effect=commit.LockBusy("busy")):
        commit.attack_island(test_args, ATT, ISL, pool=test_pool)
    assert turncount_of(test_args, test_pool, ATT) == 5


def test_a_refused_attack_on_own_island_keeps_the_turn(world, test_args, test_pool):
    set_turncount(test_args, test_pool, OWN, 5)
    with pytest.raises(ValueError):
        commit.attack_island(test_args, OWN, ISL, pool=test_pool)
    assert turncount_of(test_args, test_pool, OWN) == 5


def test_a_win_takes_the_destroyed_forts_own_stock(test_args, test_pool):
    """Forts hold the island's possessions. The island's stock is on its two forts (400 and 500 gold); a win destroys
    one fort (the first one, #1) and takes that fort's own 400 gold, not a share of the island's 900."""
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            for m in (ATT, OWN):
                cur.execute(
                    "insert into empyre.__player (moniker, resources) values (%s, %s) "
                    "on conflict (moniker) do update set resources = excluded.resources",
                    (m, json.dumps({"soldiers": {"value": 100}, "gold": {"value": 0}, "grain": {"value": 300}})),
                )
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status) "
                "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set "
                "playermoniker = excluded.playermoniker, resources = excluded.resources",
                (ISL, OWN, json.dumps({})),
            )
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISL,))
            cur.execute(
                "insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                (FORT_1, ISL, json.dumps({"cannons": {"value": 3}, "gold": {"value": 400}})),
            )
            cur.execute(
                "insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                (FORT_2, ISL, json.dumps({"cannons": {"value": 3}, "gold": {"value": 500}})),
            )
        c.commit()
    one_fort_down = combat_island.FortFight(
        winner="attacker", forts_left_list=[{"moniker": FORT_2, "resources": {"gold": {"value": 500}}}],
        attacker_soldiers_left=50, rounds=2, cannonballs_spent=0,
    )
    try:
        with patch.object(combat_island, "fight_with_forts", return_value=one_fort_down):
            commit.attack_island(test_args, ATT, ISL, pool=test_pool)
        assert attacker_gold(test_args, test_pool) == 400
        # the destroyed fort (#1) is gone; the other (#2, 500 gold) remains with its stock
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("select moniker from empyre.__fort where islandmoniker = %s", (ISL,))
                assert [r["moniker"] for r in cur.fetchall()] == [FORT_2]
    finally:
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISL,))
                cur.execute("delete from empyre.__island where moniker = %s", (ISL,))
                cur.execute("delete from empyre.__newsentry where playermoniker in (%s, %s)", (ATT, OWN))
                cur.execute("delete from empyre.__player where moniker in (%s, %s)", (ATT, OWN))
            c.commit()


def test_a_lost_attack_writes_the_spent_cannonballs_back_to_the_forts(test_args, test_pool):
    """Cannonballs spent in a lost fight are written to the surviving forts in the same transaction."""
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            for m in (ATT, OWN):
                cur.execute(
                    "insert into empyre.__player (moniker, resources) values (%s, %s) "
                    "on conflict (moniker) do update set resources = excluded.resources",
                    (m, json.dumps({"soldiers": {"value": 6}, "gold": {"value": 0}})),
                )
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status) "
                "values (%s, %s, %s, 'claimed') on conflict (moniker) do update set "
                "playermoniker = excluded.playermoniker, resources = excluded.resources",
                (ISL, OWN, json.dumps({})),
            )
            cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISL,))
            for f in (FORT_1, FORT_2):
                cur.execute(
                    "insert into empyre.__fort (moniker, islandmoniker, resources) values (%s, %s, %s)",
                    (f, ISL, json.dumps({"cannons": {"value": 3}, "cannonballs": {"value": 20}})),
                )
        c.commit()
    try:
        with patch.object(
            combat_island, "round_result", return_value="defender"
        ):
            result = commit.attack_island(test_args, ATT, ISL, pool=test_pool)
        assert result["result"] == "defender"
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute(
                    "select coalesce(sum((resources->'cannonballs'->>'value')::int), 0) as b "
                    "from empyre.__fort where islandmoniker = %s",
                    (ISL,),
                )
                left = int(cur.fetchone()["b"])
        assert left < 40, "the lost fight must have spent some cannonballs, and the forts must keep the rest"
    finally:
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("delete from empyre.__fort where islandmoniker = %s", (ISL,))
                cur.execute("delete from empyre.__island where moniker = %s", (ISL,))
                cur.execute("delete from empyre.__newsentry where playermoniker in (%s, %s)", (ATT, OWN))
                cur.execute("delete from empyre.__player where moniker in (%s, %s)", (ATT, OWN))
            c.commit()
