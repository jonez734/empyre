"""Closing the discovery gaps: ships at sea are counted, and defended unowned islands cannot be claimed."""

import argparse
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from empyre.island import discover, lib as islandlib
from empyre.ship import lib as shiplib

sail = importlib.import_module("empyre.ship.sail")


def test_ships_at_sea_is_the_other_sailing_ships_plus_the_mover():
    assert shiplib.fleet_at_sea(others_sailing=2) == 3
    assert shiplib.fleet_at_sea(others_sailing=0) == 1


def test_sailing_count_without_a_database_is_zero():
    assert shiplib.sailing_count(None, "p1", exclude="s1") == 0


def test_a_defended_island_cannot_be_claimed():
    assert discover.claim_blocked({"soldiers": {"value": 5}}) is True


def test_an_undefended_island_can_be_claimed():
    assert discover.claim_blocked({"soldiers": {"value": 0}}) is False
    assert discover.claim_blocked({}) is False
    assert discover.claim_blocked(None) is False


def test_no_unowned_island_at_the_sea_is_none_without_a_database():
    assert islandlib.find_unowned_island(None, "sea:north") is None


def test_exploring_a_defended_unowned_island_refuses_and_charges_nothing():
    target = {"moniker": "Old Isle", "resources": {"soldiers": {"value": 4}}}
    with patch.object(discover, "choose", return_value="E"), patch.object(
        islandlib, "find_unowned_island", return_value=target
    ), patch.object(discover, "claim_island") as claim, patch(
        "bbsengine6.bank.BankService"
    ) as bank, patch("bbsengine6.io.echo", lambda *a, **k: None):
        result = discover.on_arrival(SimpleNamespace(moniker="p1"), ships_at_sea=1, sea="sea:north", args=None)
    assert result is None
    claim.assert_not_called()
    bank.assert_not_called()


def test_exploring_an_undefended_unowned_island_claims_that_island():
    target = {"moniker": "Old Isle", "resources": {"soldiers": {"value": 0}}}
    with patch.object(discover, "choose", return_value="E"), patch.object(
        islandlib, "find_unowned_island", return_value=target
    ), patch.object(discover, "claim_island", return_value="Old Isle") as claim, patch.object(
        discover, "claim_cost", return_value=1100
    ), patch.object(discover, "roll_explore", return_value=2), patch.object(
        discover, "apply_colony", return_value={}
    ), patch("bbsengine6.io.echo", lambda *a, **k: None):
        result = discover.on_arrival(SimpleNamespace(moniker="p1"), ships_at_sea=1, sea="sea:north", args=None)
    assert result == "Old Isle"
    assert claim.call_args.kwargs["target"] == target


def test_arriving_counts_the_ships_already_at_sea():
    ship = SimpleNamespace(moniker="s1", location="mainland", navigator=True, status="docked", playermoniker="p1")
    seen = {}
    with patch.object(sail, "choose_destination", return_value="sea:north"), patch.object(
        sail, "owned_island_names", return_value=[]
    ), patch.object(shiplib, "sailing_count", return_value=2), patch(
        "empyre.quests.islandofspice.main.main", lambda *a, **k: None
    ), patch.object(sail.io, "echo", lambda *a, **k: None), patch.object(
        discover, "on_arrival", side_effect=lambda *a, **k: seen.update(k)
    ):
        sail.main(argparse.Namespace(), player=SimpleNamespace(moniker="p1"), ship=ship)
    assert seen["ships_at_sea"] == 3
