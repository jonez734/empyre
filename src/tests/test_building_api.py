"""Empyre Building is the base entity for Shop-enabled and Building-only facilities."""

from datetime import datetime, timezone

import pytest

from bbsengine6 import bank, database
from bbsengine6.bank.account import Account
from bbsengine6.shop import lib as shop_lib
from empyre import building

SHOP = "zz_building_api_shop"
ACCOUNT = "zz_building_api_bank"
ALT_ACCOUNT = "zz_building_api_bank_alt"
OWNER = "zz_building_api_owner"


def _cleanup(args, pool):
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP,))
            cur.execute("delete from bank.__transaction where accountid in "
                        "(select id from bank.__account where moniker in (%s, %s))", (ACCOUNT, ALT_ACCOUNT))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (ACCOUNT, ALT_ACCOUNT))
            cur.execute("delete from engine.__member where moniker = %s", (OWNER,))
        conn.commit()


@pytest.fixture
def building_shop_world(test_args, test_pool):
    _cleanup(test_args, test_pool)
    yield
    _cleanup(test_args, test_pool)


def test_ensure_shop_creates_a_building_shared_shop_and_menu_binding(building_shop_world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as conn:
        record = building.ensure_shop(
            test_args, conn, SHOP, "market", "town", "town", ACCOUNT, "market.main"
        )
        assert record["kind"] == "market"
        assert record["location"] == "town"
        assert record["bankaccount"] == ACCOUNT
        assert building.shop_consistency_error(conn, SHOP) is None
        assert record in building.list_buildings(conn)
        assert record in building.list_buildings(conn, kind="market")
        assert all(row["kind"] == "market" for row in building.list_buildings(conn, kind="market"))
        conn.commit()

    with database.connect(test_args, pool=test_pool) as conn:
        base = building.get(conn, SHOP)
        with database.cursor(conn) as cur:
            cur.execute("select bankaccount, ownermoniker from shop.__shop where moniker = %s", (SHOP,))
            shop = cur.fetchone()
            cur.execute("select location from empyre.__shop where moniker = %s", (SHOP,))
            route = cur.fetchone()
    assert base["bankaccount"] == shop["bankaccount"] == ACCOUNT
    assert base["ownermoniker"] == shop["ownermoniker"] is None
    assert route["location"] == "town"


def test_building_account_and_owner_are_authoritative_for_the_shop(building_shop_world, test_args, test_pool):
    Account(test_args).ensure(ALT_ACCOUNT, currency="coins", conn=None, pool=test_pool)
    with database.connect(test_args, pool=test_pool) as conn:
        building.ensure_shop(test_args, conn, SHOP, "ironworks", "town", "town", ACCOUNT, "ironworks.main")
        changed = database.update(
            test_args, "shop.__shop", SHOP, {"bankaccount": ALT_ACCOUNT}, primarykey="moniker",
            conn=conn, commit=False, raise_on_error=True,
        )
        assert changed is True
        assert "bank account" in building.shop_consistency_error(conn, SHOP)
        conn.rollback()

    with database.connect(test_args, pool=test_pool) as conn:
        building.ensure_shop(test_args, conn, SHOP, "ironworks", "town", "town", ACCOUNT, "ironworks.main")
        database.insert(
            test_args,
            "engine.__member",
            {"moniker": OWNER, "email": "building-owner@empyre.local", "loginid": OWNER,
             "tz": "UTC", "datecreated": datetime.now(timezone.utc), "credits": 0},
            primarykey="moniker", returnid=False, on_conflict="nothing", conflict="moniker",
            conn=conn, commit=False, raise_on_error=True,
        )
        result = building.set_owner(test_args, conn, SHOP, OWNER, sysop=True)
        assert result["success"] is True
        assert building.shop_consistency_error(conn, SHOP) is None
        conn.commit()

    with database.connect(test_args, pool=test_pool) as conn:
        base = building.get(conn, SHOP)
        with database.cursor(conn) as cur:
            cur.execute("select ownermoniker from shop.__shop where moniker = %s", (SHOP,))
            owner = cur.fetchone()["ownermoniker"]
        assert base["ownermoniker"] == owner == OWNER
        result = building.clear_owner(test_args, conn, SHOP, sysop=True)
        assert result["success"] is True
        assert building.shop_consistency_error(conn, SHOP) is None
        conn.commit()


def test_shop_building_backfill_migration_is_idempotent(building_shop_world, test_args, test_pool):
    """Simulate a legacy Empyre Shop row without a Building link, apply the migration, then roll everything back."""
    with database.connect(test_args, pool=test_pool, auto_commit=False) as conn:
        with database.cursor(conn) as cur:
            cur.execute("alter table empyre.__shop drop constraint if exists fk_empyre_shop_building")
        Account(test_args).ensure(ACCOUNT, currency="coins", conn=conn)
        shop_lib.ensure_shop(conn, SHOP, ACCOUNT, "market.main")
        database.insert(
            test_args, "empyre.__shop", {"moniker": SHOP, "location": "town"},
            primarykey="moniker", returnid=False, on_conflict="nothing", conflict="moniker",
            conn=conn, commit=False, raise_on_error=True,
        )
        assert building.get(conn, SHOP) is None
        assert database.importsql(test_args, "migrate_shop_buildings.sql", package="empyre.sql", conn=conn) is True
        migrated = building.get(conn, SHOP)
        assert migrated["kind"] == SHOP
        assert migrated["location"] == "town"
        assert migrated["bankaccount"] == ACCOUNT
        assert building.shop_consistency_error(conn, SHOP) is None
        assert database.importsql(test_args, "migrate_shop_buildings.sql", package="empyre.sql", conn=conn) is True
        conn.rollback()


@pytest.mark.parametrize("location", ["mainland", "town", "island:zz_island_1"])
def test_building_locations_accept_the_documented_forms(location):
    assert building.valid_location(location) is True


@pytest.mark.parametrize("location", ["", "island:", "island:has space", "sea", "island:one:two"])
def test_building_locations_reject_unsupported_forms(location):
    assert building.valid_location(location) is False
