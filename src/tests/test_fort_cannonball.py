"""fort/cannonball.py: the fort's cannonball rules (firing, defence, and the pure install rule), and the cap per cannon.

Written before the module exists, so the first run fails for the right reason.
"""

import pytest

from empyre.fort import cannonball


def _fort(moniker, balls, cannons=0):
    return {"moniker": moniker, "resources": {"cannonballs": {"value": balls}, "cannons": {"value": cannons}}}


def test_balls_reads_the_fort_stock():
    assert cannonball.balls(_fort("f1", 7)) == 7


def test_defence_is_the_sum_of_every_forts_stock():
    assert cannonball.defence_cannonballs([_fort("f1", 3), _fort("f2", 5)]) == 8


def test_fire_takes_from_the_fullest_fort_first_and_keeps_the_original_order():
    forts = [_fort("small", 2), _fort("big", 9)]
    out = cannonball.fire(forts, 4)
    assert [f["moniker"] for f in out] == ["small", "big"]
    assert cannonball.balls(out[0]) == 2
    assert cannonball.balls(out[1]) == 5


def test_fire_does_not_change_its_input():
    forts = [_fort("f1", 5)]
    cannonball.fire(forts, 3)
    assert cannonball.balls(forts[0]) == 5


def test_a_fort_with_no_balls_does_not_fire():
    out = cannonball.fire([_fort("empty", 0), _fort("full", 3)], 10)
    assert cannonball.balls(out[0]) == 0
    assert cannonball.balls(out[1]) == 0


def test_the_cap_is_ten_balls_per_cannon():
    assert cannonball.CANNONBALLS_PER_CANNON == 10
    assert cannonball.cannonball_cap(4) == 40


def test_install_refuses_a_non_positive_amount():
    with pytest.raises(ValueError):
        cannonball.install_amount(have=10, held=0, amount=0, cap=40)


def test_install_refuses_more_than_the_player_holds():
    with pytest.raises(ValueError):
        cannonball.install_amount(have=3, held=0, amount=4, cap=40)


def test_install_refuses_past_the_cap():
    with pytest.raises(ValueError):
        cannonball.install_amount(have=50, held=38, amount=5, cap=40)


def test_install_accepts_a_fill_that_lands_exactly_on_the_cap():
    left, after = cannonball.install_amount(have=50, held=35, amount=5, cap=40)
    assert (left, after) == (45, 40)
