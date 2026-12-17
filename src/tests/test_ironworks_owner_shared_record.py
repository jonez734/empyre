"""The Iron Works owner lives in the shared shop record (shop.__shop), the same table the generic owner module writes.

The old empyre.__shop.ownermoniker column is gone, so the owner can only be in the shared record. Runs against zoid6test; the owner is
reset afterwards. Written before the change, so the first run fails for the right reason.
"""

import importlib

import pytest

from bbsengine6 import database
from empyre.building import get as get_building
from tests.helpers import ensure_test_shop_building

PLAYER = "zz_owner_shared"
SHOP_NAME = "zz_owner_shared_shop"
SHOP_ACCOUNT = "zz_owner_shared_bank"


@pytest.fixture
def world(test_args, test_pool, monkeypatch):
    from bbsengine6 import bank
    from empyre.town.ironworks import service

    monkeypatch.setattr(service, "SHOP", SHOP_NAME)
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from bank.__account where moniker = %s", (SHOP_ACCOUNT,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from engine.__member where moniker = %s", (PLAYER,))
            cur.execute("insert into bank.__account (moniker, balance, currency) values (%s, 0, 'coins')",
                        (SHOP_ACCOUNT,))
            cur.execute("insert into empyre.__player (moniker) values (%s) on conflict (moniker) do nothing", (PLAYER,))
            cur.execute("insert into engine.__member (moniker, email, loginid, tz, datecreated, credits) "
                        "values (%s, %s, %s, 'UTC', now(), 0) on conflict (moniker) do nothing",
                        (PLAYER, "zz@empyre.local", PLAYER))
            ensure_test_shop_building(test_args, c, SHOP_NAME, SHOP_ACCOUNT,
                                      kind="ironworks", building_location="town", route_location="town",
                                      modulepath="ironworks.main")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from engine.__member where moniker = %s", (PLAYER,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from bank.__account where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()


def _shared_owner(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select ownermoniker from shop.__shop where moniker = %s", (SHOP_NAME,))
            return cur.fetchone()["ownermoniker"]


def _old_owner_column_exists(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from information_schema.columns "
                        "where table_schema = 'empyre' and table_name = '__shop' and column_name = 'ownermoniker'")
            return cur.fetchone()["n"] > 0


def test_set_owner_writes_the_shared_record_not_the_old_table(world, test_args, test_pool):
    service = importlib.import_module("empyre.town.ironworks.service")
    assert service.set_owner(test_args, PLAYER, sysop=True, pool=test_pool)["success"] is True
    assert _shared_owner(test_args, test_pool) == PLAYER
    with database.connect(test_args, pool=test_pool) as conn:
        record = get_building(conn, SHOP_NAME)
    assert record is not None and record["ownermoniker"] == PLAYER
    assert _old_owner_column_exists(test_args, test_pool) is False


def test_clear_owner_clears_the_shared_record(world, test_args, test_pool):
    service = importlib.import_module("empyre.town.ironworks.service")
    service.set_owner(test_args, PLAYER, sysop=True, pool=test_pool)
    assert service.clear_owner(test_args, sysop=True, pool=test_pool)["success"] is True
    assert _shared_owner(test_args, test_pool) is None
    with database.connect(test_args, pool=test_pool) as conn:
        record = get_building(conn, SHOP_NAME)
    assert record is not None and record["ownermoniker"] is None


def test_read_owner_reads_the_shared_record(world, test_args, test_pool):
    main = importlib.import_module("empyre.town.ironworks.main")
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop set ownermoniker = %s where moniker = %s", (PLAYER, SHOP_NAME))
            cur.execute("update empyre.__building set ownermoniker = %s where moniker = %s", (PLAYER, SHOP_NAME))
        c.commit()
    assert main.read_owner(test_args, pool=test_pool) == PLAYER
