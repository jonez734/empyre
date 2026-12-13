"""empyre.startup.helpers: ensure_town_shop and ensure_items.

ensure_town_shop creates one town shop: its bank account (bbsengine6 Account.ensure, coins), the shared shop record
(bbsengine6 ensure_shop), and the empyre town row (empyre.__shop, which references shop.__shop). Every write runs on
the one conn it is given. A rerun changes nothing. The commit is the caller's.

ensure_items writes a shop's items and stock with on-conflict-do-nothing, so a rerun leaves existing rows alone.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

helpers = importlib.import_module("empyre.startup.helpers")


class _Cur:
    def __init__(self):
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.executed.append((" ".join(str(sql).split()), params))

    def fetchone(self):
        return None


def _conn():
    cur = _Cur()
    conn = MagicMock()
    conn.cursor.return_value = cur
    return conn, cur


def _args():
    return MagicMock(debug=False, databasename="zoid6test")


# ---- ensure_town_shop ---------------------------------------------------

@pytest.mark.unit
def test_ensure_town_shop_creates_the_account_with_the_coins_currency():
    conn, cur = _conn()
    with patch.object(helpers, "Account") as acct, patch.object(helpers, "shop_lib"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
    call = acct.return_value.ensure.call_args
    assert call.args[0] == "ironworks_bank"
    assert call.kwargs.get("currency") == "coins"


@pytest.mark.unit
def test_ensure_town_shop_uses_the_passed_conn_for_the_account_and_the_shop():
    conn, cur = _conn()
    with patch.object(helpers, "Account") as acct, patch.object(helpers, "shop_lib") as shop:
        helpers.ensure_town_shop(_args(), "market", "town", "barbarians_bank", "market.main", conn=conn)
    assert acct.return_value.ensure.call_args.kwargs.get("conn") is conn
    assert shop.ensure_shop.call_args.args[0] is conn


@pytest.mark.unit
def test_ensure_town_shop_writes_the_shared_record_before_the_town_row():
    conn, cur = _conn()
    order = []
    with patch.object(helpers, "Account") as acct, patch.object(helpers, "shop_lib") as shop:
        shop.ensure_shop.side_effect = lambda *a, **k: order.append("shop")
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
    town = [sql for sql, _ in cur.executed if "insert into empyre.__shop" in sql]
    assert town, "the town row is written"
    assert order == ["shop"]


@pytest.mark.unit
def test_ensure_town_shop_writes_the_town_row_with_moniker_and_location_only():
    conn, cur = _conn()
    with patch.object(helpers, "Account"), patch.object(helpers, "shop_lib"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
    town = [(sql, p) for sql, p in cur.executed if "insert into empyre.__shop" in sql]
    sql, params = town[0]
    assert params[:2] == ("ironworks", "town")
    assert "status" not in sql and "modulepath" not in sql and "dateupdated" not in sql


@pytest.mark.unit
def test_ensure_town_shop_does_not_commit_the_callers_conn():
    conn, cur = _conn()
    with patch.object(helpers, "Account"), patch.object(helpers, "shop_lib"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
    conn.commit.assert_not_called()


@pytest.mark.unit
def test_ensure_town_shop_refuses_a_missing_conn_before_any_write():
    with pytest.raises(ValueError, match="conn"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main")


@pytest.mark.unit
def test_ensure_town_shop_refuses_an_empty_moniker_before_any_write():
    conn, cur = _conn()
    with patch.object(helpers, "Account") as acct:
        with pytest.raises(ValueError):
            helpers.ensure_town_shop(_args(), "", "town", "ironworks_bank", "ironworks.main", conn=conn)
    acct.return_value.ensure.assert_not_called()
    assert cur.executed == []


@pytest.mark.unit
def test_ensure_town_shop_creates_both_shops_with_their_own_accounts():
    """ironworks and market each get their own account; neither writes the other's row."""
    conn, cur = _conn()
    with patch.object(helpers, "Account") as acct, patch.object(helpers, "shop_lib") as shop:
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
        helpers.ensure_town_shop(_args(), "market", "town", "barbarians_bank", "market.main", conn=conn)
    accounts = [c.args[0] for c in acct.return_value.ensure.call_args_list]
    assert accounts == ["ironworks_bank", "barbarians_bank"]
    shops = [c.args[1] for c in shop.ensure_shop.call_args_list]
    assert shops == ["ironworks", "market"]


# ---- ensure_items ---------------------------------------------------------

@pytest.mark.unit
def test_ensure_items_writes_each_item_with_on_conflict_nothing():
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": 10}})
    kwargs = db.insert.call_args_list
    item_calls = [c for c in kwargs if c.args[1] == "shop.__shop_item"]
    assert item_calls, "the item row is written through database.insert"
    assert item_calls[0].kwargs.get("on_conflict") == "nothing"
    assert item_calls[0].kwargs.get("conflict") == ["moniker"]
    assert item_calls[0].kwargs.get("conn") is conn


@pytest.mark.unit
def test_ensure_items_writes_the_stock_row_for_the_shop():
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": 10}})
    stock = [c for c in db.insert.call_args_list if c.args[1] == "shop.__shop_storage"]
    assert stock, "the stock row is written"
    items = stock[0].args[2]
    assert items["shopmoniker"] == "market" and items["itemmoniker"] == "grain" and items["count"] == 10
    assert stock[0].kwargs.get("conflict") == ["shopmoniker", "itemmoniker"]


@pytest.mark.unit
def test_ensure_items_refuses_a_negative_stock_before_any_write():
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        with pytest.raises(ValueError, match="stock"):
            helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": -1}})
    db.insert.assert_not_called()


@pytest.mark.unit
def test_ensure_items_failures_raise_rather_than_return_false():
    """install writes opt in to raise_on_error: a failed write must stop the install, not pass silently."""
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": 10}})
    for c in db.insert.call_args_list:
        assert c.kwargs.get("raise_on_error") is True


@pytest.mark.unit
def test_ensure_items_writes_no_hotkey():
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": 10}})
    assert not any("hotkey" in str(c) for c in db.insert.call_args_list)


@pytest.mark.unit
def test_ensure_items_stamps_the_update_time_on_both_rows():
    """The column has no default and database.insert has no now(): a NULL would leave the row undated. Each row is
    stamped with a real time."""
    conn = MagicMock()
    with patch.object(helpers, "database") as db:
        helpers.ensure_items(_args(), conn, "market", {"grain": {"price": 4, "buyprice": 2, "stock": 10}})
    for c in db.insert.call_args_list:
        assert c.args[2]["dateupdated"] is not None
