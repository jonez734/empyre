"""Sailing rules: a ship moves between ports and seas, needs a navigator, and sets its status.

Ports are `mainland` and any island row. Seas are the named sea locations. A ship at a sea is `sailing`; at a port it is
`docked`. These tests use plain objects, so no database is needed.
"""

import argparse
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from empyre.ship import sail


SEAS = ("sea:north", "sea:south", "sea:east")


def _ship(location="mainland", navigator=True, status="docked", decommissioned=False):
    return SimpleNamespace(
        moniker="s1",
        location=location,
        navigator=navigator,
        status=status,
        playermoniker="p1",
    )


def _player(moniker="p1"):
    return SimpleNamespace(moniker=moniker)


def _args():
    return argparse.Namespace(debug=False)


class TestDestinations:
    def test_seas_are_the_named_seas(self):
        assert sail.SEAS == SEAS

    def test_a_port_is_mainland_or_any_island(self):
        assert sail.is_port("mainland") is True
        assert sail.is_port("island:Spice Isle") is True
        assert sail.is_port("sea:north") is False

    def test_a_sea_is_a_named_sea(self):
        assert sail.is_sea("sea:east") is True
        assert sail.is_sea("mainland") is False


class TestSailMoves:
    def test_mainland_to_a_sea_sets_location_and_sailing(self):
        ship = _ship(location="mainland")
        assert sail.move(ship, "sea:north") is True
        assert ship.location == "sea:north"
        assert ship.status == "sailing"

    def test_sea_to_mainland_sets_location_and_docked(self):
        ship = _ship(location="sea:north", status="sailing")
        assert sail.move(ship, "mainland") is True
        assert ship.location == "mainland"
        assert ship.status == "docked"

    def test_sea_to_an_island_docks_there(self):
        ship = _ship(location="sea:south", status="sailing")
        assert sail.move(ship, "island:Spice Isle") is True
        assert ship.location == "island:Spice Isle"
        assert ship.status == "docked"

    def test_port_to_port_is_refused(self):
        ship = _ship(location="mainland")
        assert sail.move(ship, "island:Spice Isle") is False
        assert ship.location == "mainland"
        assert ship.status == "docked"

    def test_sea_to_sea_is_refused(self):
        ship = _ship(location="sea:north", status="sailing")
        assert sail.move(ship, "sea:east") is False
        assert ship.location == "sea:north"

    def test_unknown_destination_is_refused(self):
        ship = _ship(location="mainland")
        assert sail.move(ship, "sea:nowhere") is False
        assert ship.location == "mainland"


class TestNavigatorRequired:
    def test_a_ship_without_a_navigator_cannot_sail(self):
        ship = _ship(location="mainland", navigator=False)
        assert sail.move(ship, "sea:north") is False
        assert ship.location == "mainland"
        assert ship.status == "docked"


class TestMainReportsResult:
    def test_main_returns_true_when_the_ship_moves(self):
        ship = _ship(location="mainland")
        with patch.object(sail, "choose_destination", return_value="sea:north"), patch.object(
            sail, "on_sea_arrival"
        ), patch.object(sail.io, "echo", lambda *a, **k: None):
            assert sail.main(_args(), player=_player(), ship=ship) is True
        assert ship.location == "sea:north"

    def test_main_returns_false_when_no_destination_is_chosen(self):
        ship = _ship(location="mainland")
        with patch.object(sail, "choose_destination", return_value=None), patch.object(
            sail.io, "echo", lambda *a, **k: None
        ):
            assert sail.main(_args(), player=_player(), ship=ship) is False
        assert ship.location == "mainland"

    def test_main_still_refuses_a_missing_player_or_ship(self):
        with patch.object(sail.io, "echo", lambda *a, **k: None):
            assert sail.main(_args(), player=None, ship=_ship()) is False
            assert sail.main(_args(), player=_player(), ship=None) is False


class TestSeaArrival:
    def test_arriving_at_a_sea_fires_the_sea_hook_once(self):
        ship = _ship(location="mainland")
        calls = []
        with patch.object(sail, "on_sea_arrival", side_effect=lambda *a, **k: calls.append(1)), patch.object(
            sail, "choose_destination", return_value="sea:north"
        ), patch.object(sail.io, "echo", lambda *a, **k: None):
            sail.main(_args(), player=_player(), ship=ship, pool=None)
        assert calls == [1]

    def test_arriving_at_a_port_does_not_fire_the_sea_hook(self):
        ship = _ship(location="sea:north", status="sailing")
        calls = []
        with patch.object(sail, "on_sea_arrival", side_effect=lambda *a, **k: calls.append(1)), patch.object(
            sail, "choose_destination", return_value="mainland"
        ), patch.object(sail.io, "echo", lambda *a, **k: None):
            sail.main(_args(), player=_player(), ship=ship, pool=None)
        assert calls == []

    def test_a_refused_move_does_not_fire_the_sea_hook(self):
        ship = _ship(location="mainland", navigator=False)
        calls = []
        with patch.object(sail, "on_sea_arrival", side_effect=lambda *a, **k: calls.append(1)), patch.object(
            sail, "choose_destination", return_value="sea:north"
        ), patch.object(sail.io, "echo", lambda *a, **k: None):
            sail.main(_args(), player=_player(), ship=ship, pool=None)
        assert calls == []
