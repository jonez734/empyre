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
    assert startup._shared_shop_missing(conn) == []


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
