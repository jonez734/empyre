"""The market's shop prices live in player.RESOURCES, so market.py and the shop seed read one source.

Shop price is the sell price, buyprice the buy-back (half the price). Lumber is produced by the sawmill and has no
market.py entry. Each resource keeps its singular and plural.
"""

import pytest

from empyre import player

EXPECTED = {
    "grain": (12, 6),
    "horses": (80, 40),
    "timber": (25, 12),
    "spices": (150, 75),
    "lumber": (60, 30),
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_each_market_item_has_its_shop_price_and_buy_back(name):
    price, buy = EXPECTED[name]
    assert player.RESOURCES[name]["price"] == price
    assert player.RESOURCES[name]["buyprice"] == buy


def test_lumber_is_a_cargo_resource_named_board_with_default_zero():
    res = player.RESOURCES["lumber"]
    assert res["singular"] == "board"
    assert res["plural"] == "boards"
    assert res["ship"] == "cargo"
    assert res["default"] == 0


def test_every_resource_has_a_singular_and_plural():
    for name, res in player.RESOURCES.items():
        assert res.get("singular") and res.get("plural"), name
