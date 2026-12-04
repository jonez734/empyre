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
