"""The Iron Works moniker has one source; its bank account comes from the shared Shop record."""

import importlib


def test_every_iron_works_module_resolves_to_the_same_moniker():
    service = importlib.import_module("empyre.town.ironworks.service")
    main = importlib.import_module("empyre.town.ironworks.main")
    assert service.SHOP == main.SHOP == "ironworks"


def test_trade_and_info_read_the_bank_account_from_the_shared_shop_record():
    service = importlib.import_module("empyre.town.ironworks.service")
    main = importlib.import_module("empyre.town.ironworks.main")
    import inspect
    assert "building_service.bank_account" in inspect.getsource(service)
    assert "service.ledger" in inspect.getsource(main)


def test_the_moniker_is_defined_in_one_place():
    import inspect
    import re
    from pathlib import Path
    town = Path(importlib.import_module("empyre.town.ironworks.service").__file__).parent
    defs = []
    for f in town.glob("*.py"):
        for m in re.finditer(r'^(SHOP|IRON_WORKS_SHOP)\s*=\s*"(\w+)"', f.read_text(encoding="utf-8"), re.M):
            defs.append((f.name, m.group(1), m.group(2)))
    names = {(name, value) for _, name, value in defs}
    shop_defs = [d for d in defs if d[1] in ("SHOP", "IRON_WORKS_SHOP")]
    assert len({d[2] for d in shop_defs}) == 1, shop_defs
    assert len(shop_defs) == 1, f"the Iron Works moniker is defined {len(shop_defs)} times: {shop_defs}"
