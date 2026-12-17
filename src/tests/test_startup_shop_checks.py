"""--startup verifies the shop tables and views, the shared shop record and its bank account, the ledger shop column,
and that empyre's accounts are coins. Each check is read-only and reports what is missing."""

import importlib
from unittest.mock import MagicMock, patch

startup = importlib.import_module("empyre.startup.main")


def _conn(returns):
    """A cursor whose successive fetchone() calls return the given values, in order."""
    cur = MagicMock()
    cur.fetchone.side_effect = returns
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn


def test_a_missing_shared_shop_record_is_reported():
    conn = _conn([None])
    missing = startup._shared_shop_missing(conn)
    assert any("shop.__shop" in m and "ironworks" in m for m in missing)


def test_a_shop_record_with_no_bank_account_is_reported():
    conn = _conn([("ironworks", None)])
    missing = startup._shared_shop_missing(conn)
    assert any("bank account" in m for m in missing)


def test_a_complete_shared_shop_record_reports_nothing():
    conn = _conn([("ironworks", "ironworks_bank")])
    with patch.object(startup.building, "shop_consistency_error", return_value=None):
        assert startup._shared_shop_missing(conn) == []


def test_a_shop_without_a_building_link_is_reported():
    conn = _conn([("market", "barbarians_bank")])
    with patch.object(startup.building, "shop_consistency_error", return_value="Shop market has no Building"):
        missing = startup._shared_shop_missing(conn, "market")
    assert any("market" in message and "Building" in message for message in missing)


def test_a_missing_building_is_reported():
    with patch.object(startup.building, "get", return_value=None):
        missing = startup._building_missing(MagicMock(), "sawmill_mainland_1", "sawmill", "mainland")
    assert any("sawmill_mainland_1" in message and "missing" in message for message in missing)


def test_an_invalid_building_location_is_reported():
    record = {"kind": "market", "location": "ocean", "bankaccount": "market_bank"}
    with patch.object(startup.building, "get", return_value=record):
        missing = startup._building_missing(MagicMock(), "market", "market", "town")
    assert any("invalid location" in message and "ocean" in message for message in missing)


def test_an_unexpected_building_kind_or_location_is_reported():
    record = {"kind": "foundry", "location": "mainland", "bankaccount": "market_bank"}
    with patch.object(startup.building, "get", return_value=record):
        missing = startup._building_missing(MagicMock(), "market", "market", "town")
    assert any("kind" in message for message in missing)
    assert any("location" in message and "expected" in message for message in missing)


def test_a_building_whose_bank_account_is_missing_is_reported():
    record = {"kind": "sawmill", "location": "mainland", "bankaccount": "sawmill_mainland_1"}
    conn = _conn([None])
    with patch.object(startup.building, "get", return_value=record):
        missing = startup._building_missing(conn, "sawmill_mainland_1", "sawmill", "mainland")
    assert any("bank account" in message and "missing" in message for message in missing)


def test_a_missing_ledger_shop_column_is_reported():
    conn = _conn([None])
    missing = startup._ledger_missing(conn)
    assert any("shopmoniker" in m for m in missing)


def test_the_ledger_shop_column_present_reports_nothing():
    conn = _conn([("shopmoniker",)])
    assert startup._ledger_missing(conn) == []


def test_empyre_accounts_that_are_not_coins_are_reported():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchall.return_value = [("empyre_bank", "credits")]
    missing = startup._currency_missing(conn)
    assert any("empyre_bank" in m for m in missing)


def test_empyre_accounts_all_coins_reports_nothing():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchall.return_value = []
    assert startup._currency_missing(conn) == []


def test_the_shop_tables_and_views_are_checked():
    conn = MagicMock()
    cur = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchall.return_value = [("shop", "__shop")]
    missing = startup._shop_objects_missing(conn)
    assert any("shop_item" in m or "shop_storage" in m for m in missing)


def test_missing_base_classes_are_reported_without_dependent_selects():
    args = MagicMock()
    conn = MagicMock()
    with patch.object(startup.database, "schemaexists", return_value=True), \
            patch.object(startup.database, "classexists", side_effect=lambda _args, cls, **kw: cls != "empyre.__building"), \
            patch.object(startup, "schema_owner", return_value=startup.OWNER), \
            patch.object(startup, "_relation_owners") as relation_owners:
        missing = startup._missing_items(args, conn)
    assert any("empyre.__building is missing" in message for message in missing)
    relation_owners.assert_not_called()
