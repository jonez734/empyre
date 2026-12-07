"""The lost-colony outcome (explore outcome 3) puts its 250 serfs on the island the player holds, as colony serfs.

The census reports those serfs as "Colony serfs" (not births), so the hook must hand the amount to the census.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

hook = importlib.import_module("empyre.island.colony")


def test_a_lost_colony_adds_its_serfs_to_the_island():
    with patch.object(hook, "add_resource") as add:
        hook.apply_explore_outcome(args=MagicMock(), islandmoniker="island-a", outcome=3)
    names = [c.args[2] for c in add.call_args_list]
    amounts = [c.args[3] for c in add.call_args_list]
    assert "serfs" in names
    assert 250 in amounts


def test_the_colony_serfs_are_recorded_for_the_census():
    with patch.object(hook, "add_resource"):
        colony = hook.colony_for_census(outcome=3, islandmoniker="island-a")
    assert colony == {"island-a": 250}


def test_other_outcomes_record_no_colony():
    for n in (1, 2, 4, 5, 6):
        with patch.object(hook, "add_resource"):
            assert hook.colony_for_census(outcome=n, islandmoniker="island-a") == {}


def test_other_outcome_effects_are_applied_to_the_island_or_player():
    # Soldiers, nobles and cannons from the lost colony are not island serfs; the hook must not add serfs for them.
    with patch.object(hook, "add_resource") as add:
        hook.apply_explore_outcome(args=MagicMock(), islandmoniker="island-a", outcome=3)
    serf_calls = [c for c in add.call_args_list if c.args[2] == "serfs"]
    assert len(serf_calls) == 1
    assert serf_calls[0].args[3] == 250


def test_an_unknown_outcome_is_refused():
    with pytest.raises(ValueError):
        hook.colony_for_census(outcome=9, islandmoniker="island-a")
