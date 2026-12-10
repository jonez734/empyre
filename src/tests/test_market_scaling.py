"""market.py takes each item's base price from player.RESOURCES and keeps its divisor for the scaling.

Price for a player holding ``h`` is ``base + h // divisor``. Land has no RESOURCES price, so its base stays a literal.
"""

from empyre import player
import importlib

market = importlib.import_module("empyre.market.main")


def _trade(name):
    for n, base, divisor in market.TRADES:
        if n == name:
            return base, divisor
    raise KeyError(name)


def test_grain_base_comes_from_resources_and_the_divisor_stays_in_market():
    assert _trade("grain") == (player.RESOURCES["grain"]["price"], 50)


def test_each_scaled_item_base_matches_its_resources_price():
    for name in ("grain", "horses", "timber", "spices"):
        base, _ = _trade(name)
        assert base == player.RESOURCES[name]["price"], name


def test_grain_price_scales_with_holding():
    base, divisor = _trade("grain")
    assert base + 0 // divisor == 12
    assert base + 100 // divisor == 14


def test_horses_price_scales_with_holding():
    base, divisor = _trade("horses")
    assert base + 0 // divisor == 80
    assert base + 20 // divisor == 81


def test_land_keeps_its_literal_base_because_it_has_no_resources_price():
    assert _trade("land") == (15, 100)
    assert "price" not in player.RESOURCES["land"]
