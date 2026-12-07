"""Exploring a sighted island rolls an outcome; the lost colony (3) lands its serfs on the island claimed by that explore."""

from types import SimpleNamespace
from unittest.mock import patch

from empyre.island import discover


def test_an_explore_that_claims_rolls_an_outcome_and_applies_the_colony():
    player = SimpleNamespace(moniker="p1")
    with patch.object(discover, "sighting", return_value=True), patch.object(
        discover, "choose", return_value="E"
    ), patch.object(discover, "claim_cost", return_value=1100), patch.object(
        discover, "claim_island", return_value="Pearl Rock"
    ), patch.object(discover, "roll_explore", return_value=3) as roll, patch.object(
        discover, "apply_colony"
    ) as apply:
        name = discover.on_arrival(player, ships_at_sea=1, sea="sea:north", args=None)
    assert name == "Pearl Rock"
    roll.assert_called_once()
    apply.assert_called_once()
    assert apply.call_args.kwargs.get("outcome") == 3 or apply.call_args.args[-1] == 3


def test_a_continue_rolls_nothing():
    with patch.object(discover, "sighting", return_value=True), patch.object(
        discover, "choose", return_value="C"
    ), patch.object(discover, "roll_explore") as roll:
        discover.on_arrival(SimpleNamespace(moniker="p1"), ships_at_sea=1, sea="sea:north", args=None)
    roll.assert_not_called()


def test_a_refused_defended_island_rolls_nothing():
    with patch.object(discover, "sighting", return_value=True), patch.object(
        discover, "choose", return_value="E"
    ), patch.object(discover, "find_unowned_island", create=True, return_value=None), patch.object(
        discover, "claim_island", return_value=None
    ), patch.object(discover, "roll_explore") as roll:
        discover.on_arrival(SimpleNamespace(moniker="p1"), ships_at_sea=1, sea="sea:north", args=None)
    roll.assert_not_called()
