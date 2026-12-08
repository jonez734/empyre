"""Discovery on arrival at a sea: a sighting offers explore or continue; explore pays and claims the island."""

from types import SimpleNamespace
from unittest.mock import patch

from empyre.island import discover


def test_no_sighting_means_no_prompt():
    with patch.object(discover, "sighting", return_value=False) as s:
        assert discover.on_arrival(SimpleNamespace(), ships_at_sea=1, sea="sea:north") is None
    s.assert_called_once()


def test_explore_claims_the_island_at_the_sea_and_charges_the_cost():
    calls = {}

    def fake_claim(args, player, sea, cost, **kw):
        calls["claim"] = (player.moniker, sea, cost)
        return "Pearl Rock"

    player = SimpleNamespace(moniker="p1")
    with patch.object(discover, "sighting", return_value=True), patch.object(
        discover, "choose", return_value="E"
    ), patch.object(discover, "claim_cost", return_value=1100), patch.object(
        discover, "claim_island", side_effect=fake_claim
    ), patch.object(discover, "roll_explore", return_value=2), patch.object(discover, "apply_colony", return_value={}):
        name = discover.on_arrival(player, ships_at_sea=1, sea="sea:north", args=None)
    assert name == "Pearl Rock"
    assert calls["claim"] == ("p1", "sea:north", 1100)


def test_continue_claims_nothing():
    with patch.object(discover, "sighting", return_value=True), patch.object(
        discover, "choose", return_value="C"
    ), patch.object(discover, "claim_island") as claim:
        assert discover.on_arrival(SimpleNamespace(moniker="p1"), ships_at_sea=1, sea="sea:north", args=None) is None
    claim.assert_not_called()


def test_arriving_at_a_sea_runs_discovery():
    import argparse
    import importlib

    sail = importlib.import_module("empyre.ship.sail")
    ship = SimpleNamespace(moniker="s1", location="mainland", navigator=True, status="docked")
    seen = []
    with patch.object(sail, "choose_destination", return_value="sea:north"), patch.object(
        sail, "owned_island_names", return_value=[]
    ), patch("empyre.quests.islandofspice.main.main", lambda *a, **k: None), patch.object(
        sail.io, "echo", lambda *a, **k: None
    ), patch.object(discover, "on_arrival", side_effect=lambda *a, **k: seen.append(a)):
        sail.main(argparse.Namespace(), player=SimpleNamespace(moniker="p1"), ship=ship)
    assert len(seen) == 1
