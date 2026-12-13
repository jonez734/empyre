"""empyre --install creates one shop record for the Iron Works (empyre.__shop, moniker "ironworks").

The record is created once. A rerun finds it and changes nothing. The install list includes the shop tables and views,
and --startup verifies them.
"""

import importlib
from unittest.mock import MagicMock, patch

install_bank = importlib.import_module("empyre.bank_install")
startup = importlib.import_module("empyre.startup.main")


def test_the_install_creates_the_ironworks_shop_record():
    startup_mod = importlib.import_module("empyre.startup.main")
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert startup_mod.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main") is True
    inserts = [c.args for c in cur.execute.call_args_list if "insert into empyre.__shop " in c.args[0]]
    assert inserts, "a shop record must be inserted"
    assert "ironworks" in inserts[0][1]


def test_the_shop_record_is_insert_if_missing():
    startup_mod = importlib.import_module("empyre.startup.main")
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    startup_mod.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main")
    sql = [c.args[0] for c in cur.execute.call_args_list if "insert into empyre.__shop " in c.args[0]][0]
    assert "on conflict (moniker) do nothing" in sql


def test_the_town_row_is_in_the_install_list_and_the_item_and_stock_tables_are_shared():
    """The town row stays in empyre's install list. The item and stock tables are bbsengine6's (shop schema), loaded by
    bbsengine6's bank and shop loader, so empyre's install no longer creates them."""
    names = {c for c, _ in startup.CLASSES}
    assert "empyre.__shop" in names and "empyre.shop" in names
    for cls in ("empyre.__shop_item", "empyre.__shop_storage", "empyre.shop_item", "empyre.shop_storage"):
        assert cls not in names, f"{cls} is shared now and must not be created by empyre"
    from bbsengine6.backend import checkbank
    shared = {c for c, _ in checkbank.BANK_CLASSES}
    assert {"shop.__shop_item", "shop.__shop_storage", "shop.shop_item", "shop.shop_storage"} <= shared


def test_startup_reports_a_missing_ironworks_shop_record():
    startup_mod = importlib.import_module("empyre.startup.main")
    cur = MagicMock()
    cur.fetchone.return_value = None
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(startup_mod.database, "schemaexists", return_value=True), \
         patch.object(startup_mod.database, "classexists", return_value=True), \
         patch.object(startup_mod.checkempyre, "_schema_owner", return_value=startup_mod.OWNER), \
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
         patch.object(startup_mod.checkempyre, "_schema_owner", return_value=startup_mod.OWNER), \
         patch.object(startup_mod, "_relation_owners", return_value={}):
        missing = startup_mod._missing_items(MagicMock(), conn)
    assert not any("shop record" in m for m in missing)


def test_the_install_seeds_the_iron_works_item_rows():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    with patch.object(install_bank.bank, "BankService", return_value=MagicMock()), \
         patch.object(install_bank.ironworks_seed, "seed_items", return_value={
             "cannons": {"price": 50, "buyprice": 25, "hotkey": "1", "stock": 0},
             "cannonballs": {"price": 2, "buyprice": 1, "hotkey": "0", "stock": 0},
         }):
        install_bank.create_iron_works(MagicMock(), conn=conn, config=None)
    item_inserts = [c.args[1][0] for c in cur.execute.call_args_list if "insert into shop.__shop_item" in c.args[0]]
    assert set(item_inserts) == {"cannons", "cannonballs"}


def test_install_objects_creates_the_shop_record_before_verify_runs():
    """verify requires the Iron Works shop record, so the record must exist by the time install_objects returns."""
    startup_mod = importlib.import_module("empyre.startup.main")
    order = []
    conn = MagicMock()
    with patch.object(startup_mod, "_import_class", return_value=True), \
         patch.object(startup_mod, "_move_to_owner", side_effect=lambda c: order.append("owner") or True), \
         patch.object(startup_mod, "_grant_roles", side_effect=lambda a, c: order.append("grants") or True), \
         patch.object(startup_mod, "ensure_shop_record", side_effect=lambda c, *a, **k: order.append("record") or True):
        assert startup_mod.install_objects(MagicMock(), conn=conn) is True
    assert order.index("record") < order.index("grants")


