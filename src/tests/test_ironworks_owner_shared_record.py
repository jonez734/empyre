"""The Iron Works owner lives in the shared shop record (shop.__shop), the same table the generic owner module writes.

The old empyre.__shop.ownermoniker is no longer read or written by the Iron Works. Runs against zoid6test; the owner is
reset afterwards. Written before the change, so the first run fails for the right reason.
"""

import importlib

import pytest

from bbsengine6 import database

PLAYER = "zz_owner_shared"


@pytest.fixture
def world(test_args, test_pool):
    from bbsengine6 import bank
    bank.BankService(test_args).account.get_or_create("ironworks_bank", 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker) values (%s) on conflict (moniker) do nothing", (PLAYER,))
            cur.execute("insert into engine.__member (moniker, email, loginid, tz, datecreated, credits) "
                        "values (%s, %s, %s, 'UTC', now(), 0) on conflict (moniker) do nothing",
                        (PLAYER, "zz@empyre.local", PLAYER))
            cur.execute("insert into shop.__shop (moniker, bankaccount, status) values ('ironworks', 'ironworks_bank', 'open') "
                        "on conflict (moniker) do nothing")
            cur.execute("update shop.__shop set ownermoniker = null where moniker = 'ironworks'")
            cur.execute("update empyre.__shop set ownermoniker = null where moniker = 'ironworks'")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop set ownermoniker = null where moniker = 'ironworks'")
            cur.execute("update empyre.__shop set ownermoniker = null where moniker = 'ironworks'")
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from engine.__member where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__transaction where shopmoniker = 'ironworks'")
            cur.execute("delete from shop.__shop where moniker = 'ironworks'")
            cur.execute("delete from bank.__account where moniker = 'ironworks_bank'")
        c.commit()


def _shared_owner(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select ownermoniker from shop.__shop where moniker = 'ironworks'")
            return cur.fetchone()["ownermoniker"]


def _old_owner(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select ownermoniker from empyre.__shop where moniker = 'ironworks'")
            return cur.fetchone()["ownermoniker"]


def test_set_owner_writes_the_shared_record_not_the_old_table(world, test_args, test_pool):
    cannonball_db = importlib.import_module("empyre.town.cannonball_db")
    assert cannonball_db.set_owner(test_args, PLAYER, sysop=True, pool=test_pool)["success"] is True
    assert _shared_owner(test_args, test_pool) == PLAYER
    assert _old_owner(test_args, test_pool) is None


def test_clear_owner_clears_the_shared_record(world, test_args, test_pool):
    cannonball_db = importlib.import_module("empyre.town.cannonball_db")
    cannonball_db.set_owner(test_args, PLAYER, sysop=True, pool=test_pool)
    assert cannonball_db.clear_owner(test_args, sysop=True, pool=test_pool)["success"] is True
    assert _shared_owner(test_args, test_pool) is None


def test_read_owner_reads_the_shared_record(world, test_args, test_pool):
    info = importlib.import_module("empyre.town.ironworks_info")
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop set ownermoniker = %s where moniker = 'ironworks'", (PLAYER,))
        c.commit()
    assert info.read_owner(test_args, pool=test_pool) == PLAYER
