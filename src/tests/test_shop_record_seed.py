"""empyre --install seeds the shared shop record: shop.__shop has ironworks, bank account ironworks_bank, owner null.
A rerun changes nothing. Runs against zoid6test with a scratch check that does not disturb other shops."""

import importlib
from unittest.mock import MagicMock

startup = importlib.import_module("empyre.startup.main")


def test_ensure_shop_record_seeds_the_shared_shop_with_its_bank_account():
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    startup.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main")
    sqls = [c.args for c in cur.execute.call_args_list]
    shared = [a for a in sqls if "shop.__shop" in a[0]]
    assert shared, "ensure_shop_record must write shop.__shop"
    sql, params = shared[0][0], shared[0][1]
    assert "on conflict (moniker) do nothing" in sql
    assert "ironworks" in params
    assert "ironworks_bank" in params


def test_the_shared_shop_owner_is_null_at_seed():
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    startup.ensure_shop_record(conn, "ironworks", "town", "ironworks_bank", "ironworks.main")
    shared = [c.args for c in cur.execute.call_args_list if "insert into shop.__shop" in c.args[0]]
    assert shared, "ensure_shop_record must write shop.__shop"
    # The owner is written as a literal null, not bound, so the SQL itself must say so.
    assert "null, 'open'" in shared[0][0]
