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


# ensure_items is bbsengine6's now (bbsengine6/tests/test_shop_items_ensure.py).

@pytest.mark.unit
def test_ensure_items_is_the_bbsengine6_writer():
    assert helpers.ensure_items.__module__ == "bbsengine6.shop.items"
