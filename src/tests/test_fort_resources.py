"""Forts hold their own resources (archive: "Your forts hold all your island's possessions (equally)").

Pure rules: an island's stock is split equally across its forts; a win takes the destroyed fort's own stock; a
cannonball is a fort resource that is spent in a fight.
"""

import importlib

from empyre.player import RESOURCES

forts = importlib.import_module("empyre.fort.lib")
island_attack = importlib.import_module("empyre.combat.island_attack")

STOCK = {"serfs": 600, "grain": 400, "cannons": 30, "gold": 900, "horses": 80, "spices": 50, "exports": 20}


def test_the_island_stock_is_split_equally_across_its_forts():
    shares = forts.share_stock(STOCK, count=3)
    assert len(shares) == 3
    for name, total in STOCK.items():
        assert sum(s[name] for s in shares) == total, f"{name} must be conserved"
        assert all(s[name] == total // 3 or s[name] == total // 3 + 1 for s in shares)


def test_the_stock_is_not_lost_when_it_does_not_divide_evenly():
    shares = forts.share_stock({"gold": 10}, count=3)
    assert sum(s["gold"] for s in shares) == 10


def test_a_fort_with_no_share_of_a_stock_item_holds_zero():
    shares = forts.share_stock({"gold": 0}, count=2)
    assert all(s["gold"] == 0 for s in shares)


def test_a_win_takes_the_destroyed_fort_its_own_stock():
    fort_a = {"moniker": "isle #1", "resources": {"gold": {"value": 300}, "serfs": {"value": 200}}}
    fort_b = {"moniker": "isle #2", "resources": {"gold": {"value": 600}, "serfs": {"value": 400}}}
    loot = island_attack.loot_from_forts([fort_a], destroyed=1)
    assert loot["gold"] == 300
    assert loot["serfs"] == 200
    # the other fort keeps its stock
    assert fort_b["resources"]["gold"]["value"] == 600


def test_cannonballs_are_a_fort_resource_and_default_to_zero():
    f = {"moniker": "isle #1", "resources": {"cannons": {"value": 3}}}
    assert forts.fort_resource(f, "cannonballs") == 0


def test_cannonballs_are_a_canonical_player_counter():
    assert RESOURCES["cannonballs"]["default"] == 0
    assert RESOURCES["cannonballs"]["singular"] == "cannonball"
    assert RESOURCES["cannonballs"]["plural"] == "cannonballs"


def test_a_new_fort_starts_with_its_cannons_and_no_stock():
    res = forts.new_fort_resources()
    assert res["cannons"]["value"] == forts.CANNONS_PER_FORT
    assert all(res.get(k, {"value": 0})["value"] == 0 for k in ("gold", "serfs", "grain"))
