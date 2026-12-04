"""The island menu acts on the island a ship is docked at. A ship at island:<name> gives that name; otherwise None."""

from empyre.island import lib as islandlib


def test_a_ship_docked_at_an_island_gives_its_moniker():
    assert islandlib.island_for_ship_location("island:Spice Isle") == "Spice Isle"


def test_a_ship_at_the_mainland_has_no_island():
    assert islandlib.island_for_ship_location("mainland") is None


def test_a_ship_at_sea_has_no_island():
    assert islandlib.island_for_ship_location("sea:north") is None


def test_an_empty_island_name_is_no_island():
    assert islandlib.island_for_ship_location("island:") is None


def test_missing_location_is_no_island():
    assert islandlib.island_for_ship_location(None) is None
