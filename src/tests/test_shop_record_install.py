"""empyre --install creates one shop record for the Iron Works (empyre.__shop, moniker "ironworks").

The record is created once. A rerun finds it and changes nothing. The install list includes the shop tables and views,
and --startup verifies them.
"""

import importlib
from unittest.mock import MagicMock, patch

install_bank = importlib.import_module("empyre.bank_install")
startup = importlib.import_module("empyre.startup.main")






def test_the_town_row_is_in_the_install_list_and_the_item_and_stock_tables_are_shared():
    """Every Empyre Shop has a Building base; item/stock tables remain shared bbsengine6 objects."""
    names = {c for c, _ in startup.CLASSES}
    assert "empyre.__shop" in names and "empyre.shop" in names
    assert "empyre.__building" in names and "empyre.building" in names
    for cls in ("empyre.__shop_item", "empyre.__shop_storage", "empyre.shop_item", "empyre.shop_storage"):
        assert cls not in names, f"{cls} is shared now and must not be created by empyre"
    from bbsengine6.backend import checkbank
    shared = {c for c, _ in checkbank.BANK_CLASSES}
    assert {"shop.__shop_item", "shop.__shop_storage", "shop.shop_item", "shop.shop_storage"} <= shared
    from empyre import install
    assert install.STEPS.index("objects") < install.STEPS.index("buildings")
    assert install.STEPS.index("buildings") < install.STEPS.index("ironworks")


def test_startup_reports_a_missing_ironworks_shop_record():
    startup_mod = importlib.import_module("empyre.startup.main")
    cur = MagicMock()
    cur.fetchone.return_value = None
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(startup_mod.database, "schemaexists", return_value=True), \
         patch.object(startup_mod.database, "classexists", return_value=True), \
         patch.object(startup_mod, "schema_owner", return_value=startup_mod.OWNER), \
         patch.object(startup_mod, "_relation_owners", return_value={}):
        missing = startup_mod._missing_items(MagicMock(), conn)
    assert any("ironworks" in m and "shop record" in m for m in missing)


def test_startup_is_clean_when_the_ironworks_shop_record_exists():
    startup_mod = importlib.import_module("empyre.startup.main")
    cur = MagicMock()
    cur.fetchone.return_value = {"moniker": "ironworks", "bankaccount": "ironworks_bank"}
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(startup_mod.database, "schemaexists", return_value=True), \
         patch.object(startup_mod.database, "classexists", return_value=True), \
         patch.object(startup_mod, "schema_owner", return_value=startup_mod.OWNER), \
         patch.object(startup_mod, "_relation_owners", return_value={}), \
         patch.object(startup_mod, "_shop_record_exists", return_value=True), \
         patch.object(startup_mod, "_building_missing", return_value=[]), \
         patch.object(startup_mod, "_shared_shop_missing", return_value=[]), \
         patch.object(startup_mod, "_shop_objects_missing", return_value=[]), \
         patch.object(startup_mod, "_ledger_missing", return_value=[]), \
         patch.object(startup_mod, "_currency_missing", return_value=[]):
        missing = startup_mod._missing_items(MagicMock(), conn)
    assert not any("shop record" in m for m in missing)


def test_the_install_seeds_the_iron_works_item_rows():
    conn = MagicMock()
    args = MagicMock(debug=False)
    items = {
             "cannons": {"price": 50, "buyprice": 25, "stock": 0},
             "cannonballs": {"price": 2, "buyprice": 1, "stock": 0},
    }
    with patch("empyre.install.helpers.ensure_town_shop") as ensure_shop, \
            patch("empyre.install.helpers.ensure_items") as ensure_items, \
            patch.object(install_bank.ironworks_seed, "seed_items", return_value=items):
        install_bank.create_iron_works(args, conn=conn, config=None)
    ensure_shop.assert_called_once()
    ensure_items.assert_called_once_with(args, conn, "ironworks", items)
