"""The island attack flow (archive mdl.emp.delx2.txt:50304-50375; handbook/todo/island-attack.md).

Pure rules, no database. The fight itself is combat.island.fight; these tests cover the target summary, the choice of
target, and what a win and a loss hand back.
"""

import importlib
from unittest.mock import patch

import pytest

flow = importlib.import_module("empyre.combat.island_attack")


def fort(cannons=3):
    return {"moniker": "f", "resources": {"cannons": {"value": cannons}}}


def test_an_island_is_summarised_from_its_forts():
    s = flow.summarise([fort(3), fort(4)])
    assert s == {"forts": 2, "cannons": 7}


def test_an_island_with_no_forts_is_summarised_as_empty():
    assert flow.summarise([]) == {"forts": 0, "cannons": 0}


def test_an_island_with_no_forts_cannot_be_attacked():
    with pytest.raises(ValueError):
        flow.attack_plan(attacker="zz_a", owner="zz_b", forts=[], attacker_soldiers=100)


def test_an_island_with_too_few_cannons_cannot_be_attacked():
    with pytest.raises(ValueError):
        flow.attack_plan(attacker="zz_a", owner="zz_b", forts=[fort(1)], attacker_soldiers=100)


def test_you_cannot_attack_your_own_island():
    with pytest.raises(ValueError):
        flow.attack_plan(attacker="zz_a", owner="zz_a", forts=[fort(3)], attacker_soldiers=100)


def test_an_unowned_island_cannot_be_attacked():
    with pytest.raises(ValueError):
        flow.attack_plan(attacker="zz_a", owner=None, forts=[fort(3)], attacker_soldiers=100)


def test_a_win_destroys_forts_and_captures_serfs():
    # Archive 50337-50341: the crew takes serfs = island serfs // forts, once per fort the attacker destroyed.
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="attacker", forts_left=0, attacker_soldiers_left=50, rounds=3
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3), fort(3)], attacker_soldiers=100,
            island_stock={"serfs": 600},
        )
    assert result["winner"] == "attacker"
    assert result["forts_destroyed"] == 2
    assert result["captured_serfs"] == 600 // 2 * 2


def test_a_loss_captures_nothing_and_costs_the_attacker_soldiers():
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="defender", forts_left=1, attacker_soldiers_left=0, rounds=4
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100, island_serfs=600
        )
    assert result["winner"] == "defender"
    assert result["captured_serfs"] == 0
    assert result["soldiers_lost"] == 100


def test_captured_serfs_are_recorded_for_the_census_under_the_target_island():
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="attacker", forts_left=0, attacker_soldiers_left=50, rounds=3
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3), fort(3)], attacker_soldiers=100,
            island_stock={"serfs": 600}, islandmoniker="island-b",
        )
    assert result["captured_by_island"] == {"island-b": 600 // 2 * 2}


def test_the_fight_is_called_with_the_islands_forts_and_cannons():
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="defender", forts_left=2, attacker_soldiers_left=0, rounds=1
        )
        flow.attack_plan(attacker="zz_a", owner="zz_b", forts=[fort(3), fort(4)], attacker_soldiers=100)
    kwargs = fight.call_args.kwargs
    assert kwargs["forts"] == 2
    assert kwargs["cannons"] == 7
    assert kwargs["attacker_soldiers"] == 100


LOOT_KEYS = ("serfs", "grain", "cannons", "gold", "horses", "spices", "exports")


def test_a_win_takes_each_kind_of_island_stock_divided_by_the_fort_count():
    # Archive 50337-50352: each stock item the island holds is taken as item // forts, per fort destroyed.
    stock = {"serfs": 600, "grain": 400, "cannons": 30, "gold": 900, "horses": 80, "spices": 50, "exports": 20}
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="attacker", forts_left=0, attacker_soldiers_left=50, rounds=3
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3), fort(3)], attacker_soldiers=100,
            island_stock=stock,
        )
    loot = result["loot"]
    assert loot["serfs"] == 600 // 2 * 2
    assert loot["grain"] == 400 // 2 * 2
    assert loot["cannons"] == 30 // 2 * 2
    assert loot["gold"] == 900 // 2 * 2
    assert loot["horses"] == 80 // 2 * 2
    assert loot["spices"] == 50 // 2 * 2
    assert loot["exports"] == 20 // 2 * 2


def test_a_win_takes_nothing_extra_when_the_island_holds_no_stock():
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="attacker", forts_left=0, attacker_soldiers_left=50, rounds=3
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100, island_stock={}
        )
    assert all(v == 0 for v in result["loot"].values())


def test_a_loss_costs_the_attacker_half_their_ships_soldiers_and_a_share_of_their_stock():
    # Archive 50364-50367: the flotilla is blasted; the soldiers halve, then each stock item loses int(rnd*stock).
    with patch.object(flow.combat_island, "fight") as fight, patch.object(
        flow, "stock_share", side_effect=lambda stock: {k: v // 4 for k, v in stock.items()}
    ):
        fight.return_value = flow.combat_island.Fight(
            winner="defender", forts_left=1, attacker_soldiers_left=0, rounds=4
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100,
            attacker_stock={"grain": 400, "gold": 800},
        )
    assert result["winner"] == "defender"
    assert result["attacker_stock_lost"] == {"grain": 100, "gold": 200}
    assert result["loot"] == {k: 0 for k in LOOT_KEYS}


def test_a_loss_takes_nothing_from_the_island():
    with patch.object(flow.combat_island, "fight") as fight:
        fight.return_value = flow.combat_island.Fight(
            winner="defender", forts_left=1, attacker_soldiers_left=0, rounds=4
        )
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100,
            island_stock={"gold": 900}, attacker_stock={},
        )
    assert result["loot"] == {k: 0 for k in LOOT_KEYS}
