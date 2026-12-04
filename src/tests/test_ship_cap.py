"""The ship cap: a player can hold at most SHIPSPERSHIPYARD ships per shipyard. The count is the number of __ship rows,
so the excess to decommission is computed from that count, not from a stored 'ships' counter.
"""

from empyre.ship import lib as libship


def test_no_excess_when_under_the_cap():
    assert libship.excess_ships(ships=5, shipyards=1) == 0


def test_no_excess_at_exactly_the_cap():
    assert libship.excess_ships(ships=libship.SHIPSPERSHIPYARD, shipyards=1) == 0


def test_excess_is_the_amount_over_the_cap():
    assert libship.excess_ships(ships=13, shipyards=1) == 13 - libship.SHIPSPERSHIPYARD


def test_no_shipyards_means_every_ship_is_excess():
    assert libship.excess_ships(ships=4, shipyards=0) == 4


def test_no_ships_means_no_excess():
    assert libship.excess_ships(ships=0, shipyards=0) == 0


def test_cap_scales_with_shipyards():
    assert libship.excess_ships(ships=25, shipyards=3) == 0
    assert libship.excess_ships(ships=31, shipyards=3) == 1


def test_decommission_picks_the_newest_ships_first():
    # Retire the most recently built ships first, so the oldest keep their place in the fleet.
    ships = [
        {"moniker": "a", "datecreated": 1},
        {"moniker": "b", "datecreated": 3},
        {"moniker": "c", "datecreated": 2},
    ]
    assert libship.ships_to_retire(ships, excess=2) == ["b", "c"]


def test_decommission_retires_nothing_when_there_is_no_excess():
    ships = [{"moniker": "a", "datecreated": 1}]
    assert libship.ships_to_retire(ships, excess=0) == []


def test_decommission_never_retires_more_than_exist():
    ships = [{"moniker": "a", "datecreated": 1}]
    assert libship.ships_to_retire(ships, excess=5) == ["a"]


def test_a_build_is_refused_at_the_cap():
    # The build check is: ships + 1 must not exceed shipyards * SHIPSPERSHIPYARD. ships comes from the count.
    assert libship.can_build_ship(ships=9, shipyards=1) is True
    assert libship.can_build_ship(ships=10, shipyards=1) is False


def test_a_build_needs_a_shipyard():
    assert libship.can_build_ship(ships=0, shipyards=0) is False
