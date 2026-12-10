"""The Iron Works moniker and its bank account are defined once, in empyre.town.ironworks_seed's shop module, and every
Iron Works module reads them from there. A second literal copy could drift from the shop record the install seeds."""

import importlib


def test_every_iron_works_module_resolves_to_the_same_moniker():
    cannonball_db = importlib.import_module("empyre.town.ironworks.cannonball_db")
    info = importlib.import_module("empyre.town.ironworks.info")
    menu = importlib.import_module("empyre.town.ironworks.string_menu")
    assert cannonball_db.SHOP == info.SHOP == menu.IRON_WORKS_SHOP == "ironworks"


def test_every_iron_works_module_resolves_to_the_same_bank_account():
    cannonball_db = importlib.import_module("empyre.town.ironworks.cannonball_db")
    info = importlib.import_module("empyre.town.ironworks.info")
    assert cannonball_db.SHOP_ACCOUNT == info.SHOP_ACCOUNT == "ironworks_bank"


def test_the_moniker_is_defined_in_one_place():
    import inspect
    import re
    from pathlib import Path
    town = Path(importlib.import_module("empyre.town.ironworks.cannonball_db").__file__).parent
    defs = []
    for f in town.glob("*.py"):
        for m in re.finditer(r'^(SHOP|IRON_WORKS_SHOP|SHOP_ACCOUNT)\s*=\s*"(\w+)"', f.read_text(encoding="utf-8"), re.M):
            defs.append((f.name, m.group(1), m.group(2)))
    names = {(name, value) for _, name, value in defs}
    shop_defs = [d for d in defs if d[1] in ("SHOP", "IRON_WORKS_SHOP")]
    assert len({d[2] for d in shop_defs}) == 1, shop_defs
    assert len(shop_defs) == 1, f"the Iron Works moniker is defined {len(shop_defs)} times: {shop_defs}"
