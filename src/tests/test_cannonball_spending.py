"""Cannonballs are fort stock and are spent in an island fight (user decision). Cannon destruction is deferred.

Each round the attacker loses, the island's forts fire: q cannonballs are spent, taken from the forts holding the most
first. A round the attacker wins spends none. Cannons (the guns) are not destroyed here.
"""

import importlib
from unittest.mock import patch

fight_mod = importlib.import_module("empyre.combat.island")
spend = importlib.import_module("empyre.combat.cannonballs")


def fort(name, balls, cannons=3):
    return {"moniker": name, "resources": {"cannons": {"value": cannons}, "cannonballs": {"value": balls}}}


def test_a_lost_round_spends_q_cannonballs():
    forts = [fort("f1", 10), fort("f2", 10)]
    left = spend.fire(forts, q=3)
    assert sum(spend.balls(f) for f in left) == 17


def test_the_fort_with_the_most_cannonballs_fires_first():
    forts = [fort("f1", 2), fort("f2", 9)]
    left = spend.fire(forts, q=4)
    assert [spend.balls(f) for f in left] == [2, 5]


def test_cannonballs_never_go_negative():
    forts = [fort("f1", 2)]
    left = spend.fire(forts, q=5)
    assert spend.balls(left[0]) == 0


def test_cannons_are_not_destroyed_by_firing():
    forts = [fort("f1", 10, cannons=3)]
    left = spend.fire(forts, q=4)
    assert left[0]["resources"]["cannons"]["value"] == 3


def test_a_fort_with_no_cannonballs_does_not_fire():
    forts = [fort("f1", 0), fort("f2", 6)]
    left = spend.fire(forts, q=2)
    assert [spend.balls(f) for f in left] == [0, 4]


def test_the_defence_strength_uses_cannonballs_left_at_the_start_of_the_round():
    assert spend.defence_cannonballs([fort("f1", 4), fort("f2", 5)]) == 9


def test_with_no_cannonballs_the_defence_has_no_cannonball_strength():
    assert spend.defence_cannonballs([fort("f1", 0)]) == 0


def test_the_fight_spends_cannonballs_on_each_lost_round():
    """A lost round spends the island's cannonballs; the fight reports how many were spent and what is left."""
    forts = [fort("f1", 20), fort("f2", 20)]
    # The attacker loses every round, so forts never fall and the fight runs until the soldiers are spent.
    with patch.object(fight_mod, "round_result", return_value="defender"):
        out = fight_mod.fight_with_forts(
            attacker_soldiers=6, ships=1, nobles=1, forts=forts, island_soldiers=0
        )
    assert out.winner == "defender"
    assert out.cannonballs_spent > 0
    assert sum(spend.balls(f) for f in out.forts_left_list) == 40 - out.cannonballs_spent


def test_a_won_round_spends_no_cannonballs():
    forts = [fort("f1", 20)]
    with patch.object(fight_mod, "round_result", return_value="attacker"):
        out = fight_mod.fight_with_forts(attacker_soldiers=100, ships=1, nobles=1, forts=forts, island_soldiers=0)
    assert out.winner == "attacker"
    assert out.cannonballs_spent == 0


def test_an_island_with_no_cannonballs_has_no_cannonball_defence():
    forts = [fort("f1", 0)]
    with patch.object(fight_mod, "round_result", return_value="defender"):
        out = fight_mod.fight_with_forts(attacker_soldiers=6, ships=1, nobles=1, forts=forts, island_soldiers=0)
    assert out.cannonballs_spent == 0
