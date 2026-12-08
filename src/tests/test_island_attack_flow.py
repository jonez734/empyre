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
    # Forts hold the island's serfs: the destroyed forts' own serfs are taken.
    forts = [
        {"moniker": "f1", "resources": {"cannons": {"value": 3}, "serfs": {"value": 300}}},
        {"moniker": "f2", "resources": {"cannons": {"value": 3}, "serfs": {"value": 300}}},
    ]
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="attacker", forts_left_list=[], attacker_soldiers_left=50, rounds=3, cannonballs_spent=0)
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=100,
        )
    assert result["winner"] == "attacker"
    assert result["forts_destroyed"] == 2
    assert result["captured_serfs"] == 600


def test_a_loss_captures_nothing_and_costs_the_attacker_soldiers():
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="defender", forts_left_list=[{"moniker": "left0", "resources": {}}], attacker_soldiers_left=0, rounds=4, cannonballs_spent=0)
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100, island_serfs=600
        )
    assert result["winner"] == "defender"
    assert result["captured_serfs"] == 0
    assert result["soldiers_lost"] == 100


def test_captured_serfs_are_recorded_for_the_census_under_the_target_island():
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="attacker", forts_left_list=[], attacker_soldiers_left=50, rounds=3, cannonballs_spent=0)
        forts = [
            {"moniker": "f1", "resources": {"cannons": {"value": 3}, "serfs": {"value": 300}}},
            {"moniker": "f2", "resources": {"cannons": {"value": 3}, "serfs": {"value": 300}}},
        ]
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=100, islandmoniker="island-b",
        )
    assert result["captured_by_island"] == {"island-b": 600}


def test_the_fight_is_called_with_the_islands_forts():
    forts = [fort(3), fort(4)]
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(
            winner="defender", forts_left_list=forts, attacker_soldiers_left=0, rounds=1, cannonballs_spent=0
        )
        flow.attack_plan(attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=100)
    kwargs = fight.call_args.kwargs
    assert kwargs["forts"] == forts
    assert kwargs["attacker_soldiers"] == 100


LOOT_KEYS = ("serfs", "grain", "cannons", "gold", "horses", "spices", "exports")


def test_a_win_takes_each_kind_of_fort_stock_from_the_destroyed_forts():
    # Forts hold the island's possessions: a win takes the destroyed forts' own stock (archive docs, building forts).
    stock_a = {"serfs": 300, "grain": 200, "gold": 450, "horses": 40, "spices": 25, "exports": 10}
    stock_b = {"serfs": 300, "grain": 200, "gold": 450, "horses": 40, "spices": 25, "exports": 10}
    forts = [
        {"moniker": "f1", "resources": {"cannons": {"value": 3}, **{k: {"value": v} for k, v in stock_a.items()}}},
        {"moniker": "f2", "resources": {"cannons": {"value": 3}, **{k: {"value": v} for k, v in stock_b.items()}}},
    ]
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="attacker", forts_left_list=[], attacker_soldiers_left=50, rounds=3, cannonballs_spent=0)
        result = flow.attack_plan(attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=100)
    loot = result["loot"]
    assert loot["serfs"] == 600
    assert loot["grain"] == 400
    assert loot["gold"] == 900
    assert loot["horses"] == 80
    assert loot["spices"] == 50
    assert loot["exports"] == 20


def test_a_win_takes_nothing_extra_when_the_fort_holds_no_stock():
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="attacker", forts_left_list=[], attacker_soldiers_left=50, rounds=3, cannonballs_spent=0)
        # The island must be attackable (one fort, three cannons: archive 50316), so the fort holds the 3 cannons that
        # are its defence; those cannons are loot, so this test checks the rest of the stock is zero.
        guarded = {"moniker": "f1", "resources": {"cannons": {"value": 3}}}
        result = flow.attack_plan(attacker="zz_a", owner="zz_b", forts=[guarded], attacker_soldiers=100)
    assert {k: v for k, v in result["loot"].items() if k != "cannons"} == {
        k: 0 for k in result["loot"] if k != "cannons"
    }
    assert result["loot"]["cannons"] == 3


def test_a_loss_costs_the_attacker_half_their_ships_soldiers_and_a_share_of_their_stock():
    # Archive 50364-50367: the flotilla is blasted; the soldiers halve, then each stock item loses int(rnd*stock).
    with patch.object(flow.combat_island, "fight_with_forts") as fight, patch.object(
        flow, "stock_share", side_effect=lambda stock: {k: v // 4 for k, v in stock.items()}
    ):
        fight.return_value = flow.combat_island.FortFight(winner="defender", forts_left_list=[{"moniker": "left0", "resources": {}}], attacker_soldiers_left=0, rounds=4, cannonballs_spent=0)
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100,
            attacker_stock={"grain": 400, "gold": 800},
        )
    assert result["winner"] == "defender"
    assert result["attacker_stock_lost"] == {"grain": 100, "gold": 200}
    assert result["loot"] == {k: 0 for k in LOOT_KEYS}


def test_a_loss_takes_nothing_from_the_island():
    with patch.object(flow.combat_island, "fight_with_forts") as fight:
        fight.return_value = flow.combat_island.FortFight(winner="defender", forts_left_list=[{"moniker": "left0", "resources": {}}], attacker_soldiers_left=0, rounds=4, cannonballs_spent=0)
        result = flow.attack_plan(
            attacker="zz_a", owner="zz_b", forts=[fort(3)], attacker_soldiers=100,
            island_stock={"gold": 900}, attacker_stock={},
        )
    assert result["loot"] == {k: 0 for k in LOOT_KEYS}


def test_a_lost_attack_spends_cannonballs_from_the_islands_forts():
    forts = [
        {"moniker": "f1", "resources": {"cannons": {"value": 3}, "cannonballs": {"value": 20}}},
        {"moniker": "f2", "resources": {"cannons": {"value": 3}, "cannonballs": {"value": 20}}},
    ]
    with patch.object(flow.combat_island, "round_result", return_value="defender"):
        result = flow.attack_plan(attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=6, ships=1, nobles=1)
    assert result["winner"] == "defender"
    assert result["cannonballs_spent"] > 0
    assert result["forts_after"] is not None
    left = sum(int(f["resources"]["cannonballs"]["value"]) for f in result["forts_after"])
    assert left == 40 - result["cannonballs_spent"]


def test_a_won_attack_spends_no_cannonballs():
    forts = [{"moniker": "f1", "resources": {"cannons": {"value": 3}, "cannonballs": {"value": 20}}}]
    with patch.object(flow.combat_island, "round_result", return_value="attacker"):
        result = flow.attack_plan(attacker="zz_a", owner="zz_b", forts=forts, attacker_soldiers=100, ships=1, nobles=1)
    assert result["winner"] == "attacker"
    assert result["cannonballs_spent"] == 0
