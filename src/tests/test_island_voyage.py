"""A ship at sea can sail to any island the player owns (by moniker), and the destination list is built from those islands."""

import argparse
from types import SimpleNamespace
from unittest.mock import patch

from empyre.ship import sail


def _ship(location, navigator=True):
    return SimpleNamespace(moniker="s1", location=location, navigator=navigator, status="docked", playermoniker="p1")


def test_from_a_sea_the_destinations_include_each_owned_island():
    ship = _ship("sea:north")
    opts = sail.destinations(ship, island_names=["Spice Isle", "Pearl Rock"])
    assert "island:Spice Isle" in opts
    assert "island:Pearl Rock" in opts
    assert "mainland" in opts


def test_a_ship_can_sail_from_the_sea_to_an_owned_island():
    ship = _ship("sea:north")
    assert sail.move(ship, "island:Spice Isle") is True
    assert ship.location == "island:Spice Isle"
    assert ship.status == "docked"


def test_main_passes_the_owned_islands_to_the_destination_prompt():
    ship = _ship("sea:north")
    captured = {}

    def fake_choose(args, ship, island_names=(), **kwargs):
        captured["islands"] = list(island_names)
        return None

    with patch.object(sail, "choose_destination", side_effect=fake_choose), patch.object(sail.io, "echo", lambda *a, **k: None), patch.object(
        sail, "owned_island_names", return_value=["Spice Isle"]
    ):
        sail.main(argparse.Namespace(), player=SimpleNamespace(moniker="p1"), ship=ship)
    assert captured["islands"] == ["Spice Isle"]


def test_the_ship_menu_offers_go_ashore():
    import importlib

    ship_main = importlib.import_module("empyre.ship.main")
    letters = [o.letter for o in ship_main.ship_menu_options(lambda k, t: None)]
    assert "I" in letters


def test_go_ashore_is_only_offered_at_an_island():
    from empyre.ship import main as _unused  # noqa: F401
    import importlib

    ship_main = importlib.import_module("empyre.ship.main")
    assert ship_main.can_go_ashore(_ship("island:Spice Isle")) is True
    assert ship_main.can_go_ashore(_ship("mainland")) is False
    assert ship_main.can_go_ashore(_ship("sea:north")) is False
