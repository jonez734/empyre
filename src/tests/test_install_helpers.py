"""empyre.install.helpers: ensure_town_shop and ensure_items.

ensure_town_shop creates one town shop: its bank account (bbsengine6 Account.ensure, coins), the shared shop record
(bbsengine6 ensure_shop), and the empyre town row (empyre.__shop, which references shop.__shop). Every write runs on
the one conn it is given. A rerun changes nothing. The commit is the caller's.

ensure_items writes a shop's items and stock with on-conflict-do-nothing, so a rerun leaves existing rows alone.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

helpers = importlib.import_module("empyre.install.helpers")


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
def test_ensure_town_shop_delegates_building_shop_and_route_creation():
    conn, cur = _conn()
    args = _args()
    with patch.object(helpers.building, "ensure_shop") as ensure:
        helpers.ensure_town_shop(args, "ironworks", "town", "ironworks_bank", "ironworks.main",
                                 kind="ironworks", building_location="town", conn=conn)
    ensure.assert_called_once_with(args, conn, "ironworks", "ironworks", "town", "town",
                                   "ironworks_bank", "ironworks.main")


@pytest.mark.unit
def test_ensure_town_shop_defaults_kind_and_building_location_from_the_shop():
    conn, cur = _conn()
    with patch.object(helpers.building, "ensure_shop") as ensure:
        helpers.ensure_town_shop(_args(), "market", "town", "barbarians_bank", "market.main", conn=conn)
    assert ensure.call_args.args[2:] == ("market", "market", "town", "town", "barbarians_bank", "market.main")


@pytest.mark.unit
def test_ensure_town_shop_does_not_commit_the_callers_conn():
    conn, cur = _conn()
    with patch.object(helpers.building, "ensure_shop"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
    conn.commit.assert_not_called()


@pytest.mark.unit
def test_ensure_town_shop_refuses_a_missing_conn_before_any_write():
    with pytest.raises(ValueError, match="conn"):
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main")


@pytest.mark.unit
def test_ensure_town_shop_refuses_an_empty_moniker_before_any_write():
    conn, cur = _conn()
    with patch.object(helpers.building, "ensure_shop") as ensure:
        with pytest.raises(ValueError):
            helpers.ensure_town_shop(_args(), "", "town", "ironworks_bank", "ironworks.main", conn=conn)
    ensure.assert_not_called()
    assert cur.executed == []


@pytest.mark.unit
def test_ensure_town_shop_creates_both_shops_with_their_own_accounts():
    """ironworks and market each get their own Building/Shop identity."""
    conn, cur = _conn()
    with patch.object(helpers.building, "ensure_shop") as ensure:
        helpers.ensure_town_shop(_args(), "ironworks", "town", "ironworks_bank", "ironworks.main", conn=conn)
        helpers.ensure_town_shop(_args(), "market", "town", "barbarians_bank", "market.main", conn=conn)
    identities = [call.args[2] for call in ensure.call_args_list]
    assert identities == ["ironworks", "market"]


# ensure_items is bbsengine6's now (bbsengine6/tests/test_shop_items_ensure.py).

@pytest.mark.unit
def test_ensure_items_is_the_bbsengine6_writer():
    assert helpers.ensure_items.__module__ == "bbsengine6.shop.items"
