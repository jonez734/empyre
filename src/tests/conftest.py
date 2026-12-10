import os
import argparse

import pytest
import psycopg

from bbsengine6 import database


TEST_LOGINID = "empyre_test_user"
TEST_MEMBER_MONIKER = "test_member"


@pytest.fixture(scope="session")
def test_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--debug", action="store_true", default=False)
    defaults = {
        "databasename": os.environ.get("EMPORE_TEST_DBNAME", "zoid6test"),
        "databasehost": os.environ.get("EMPORE_TEST_DBHOST", "/var/run/postgresql"),
        "databaseport": int(os.environ.get("EMPORE_TEST_DBPORT", "5432")),
        "databaseuser": os.environ.get("EMPORE_TEST_DBUSER", "opencode"),
        "databasepassword": os.environ.get("EMPORE_TEST_DBPASS"),
    }
    database.buildargdatabasegroup(parser, defaults)
    args = parser.parse_args([])
    return args


@pytest.fixture(scope="session")
def test_pool(test_args):
    pool = database.getpool(test_args, dbname=test_args.databasename)
    test_args.pool = pool
    yield pool
    pool.close()


@pytest.fixture(scope="session")
def test_engine_member(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute(
                """
                insert into engine.__member (moniker, email, loginid, tz, datecreated, credits)
                values (%s, %s, %s, %s, now(), 100)
                on conflict (moniker) do update set
                    loginid = excluded.loginid,
                    tz = excluded.tz
                """,
                (TEST_MEMBER_MONIKER, "test@empyre.local", TEST_LOGINID, "UTC"),
            )
        conn.commit()

    yield TEST_MEMBER_MONIKER

    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute(
                "delete from engine.__member where moniker = %s",
                (TEST_MEMBER_MONIKER,),
            )
        conn.commit()


IRONWORKS_SHOP = "ironworks"


def seed_iron_works_stock(test_args, test_pool, cannons, cannonballs):
    """Make the Iron Works hold ``cannons`` and ``cannonballs`` in its shop storage, as the install does. Creates the shared
    record, the town row, the items and the stock rows if missing, so the tests run on any database the install has run
    against. The shared record needs its bank account first (shop.__shop references bank.__account)."""
    from bbsengine6 import bank
    bank.BankService(test_args).account.get_or_create("ironworks_bank", 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "insert into empyre.__shop (moniker, location, status, dateupdated, modulepath) "
                "values (%s, 'town', 'open', now(), 'ironworks.main') on conflict (moniker) do nothing",
                (IRONWORKS_SHOP,),
            )
            cur.execute(
                "insert into shop.__shop (moniker, bankaccount, status, modulepath, dateupdated) "
                "values (%s, 'ironworks_bank', 'open', 'ironworks.main', now()) on conflict (moniker) do nothing",
                (IRONWORKS_SHOP,),
            )
            for item in ("cannons", "cannonballs"):
                cur.execute(
                    "insert into shop.__shop_item (moniker, status, dateupdated, modulepath) "
                    "values (%s, 'open', now(), 'ironworks.main') on conflict (moniker) do nothing",
                    (item,),
                )
            for item, count in (("cannons", cannons), ("cannonballs", cannonballs)):
                cur.execute(
                    "insert into shop.__shop_storage (shopmoniker, itemmoniker, count, dateupdated) "
                    "values (%s, %s, %s, now()) on conflict (shopmoniker, itemmoniker) do update set count = excluded.count",
                    (IRONWORKS_SHOP, item, count),
                )
        c.commit()


def clear_iron_works_stock(test_args, test_pool):
    """Remove the test stock rows. The shop and its items are left, as the install leaves them."""
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from shop.__shop_storage where shopmoniker = %s", (IRONWORKS_SHOP,))
        c.commit()


@pytest.fixture(scope="function")
def iron_works_stock(test_args, test_pool):
    """The Iron Works with 4 cannons and 10 cannonballs in stock, for the stock tests. Restored to empty after."""
    seed_iron_works_stock(test_args, test_pool, cannons=4, cannonballs=10)
    yield
    clear_iron_works_stock(test_args, test_pool)


@pytest.fixture(scope="function")
def db_conn(test_args, test_pool, test_engine_member):
    conn = test_pool.getconn()
    conn.autocommit = False
    yield conn
    conn.rollback()
    test_pool.putconn(conn)


@pytest.fixture(scope="function")
def test_player(test_args, test_pool, db_conn):
    class DummyPlayer:
        pass

    player = DummyPlayer()
    player.args = test_args
    player.pool = test_pool
    player.moniker = "test_player"
    player.membermoniker = TEST_MEMBER_MONIKER
    player.shipyards = 1
    player.ships = 0
    player.resources = {}
    player.attributes = {}

    def dummy_save(force=False, commit=True):
        if commit and db_conn:
            db_conn.commit()

    player.save = dummy_save
    player.adjust = lambda: True
    def dummy_getresource(name, **kwargs):
        # Match the real Player.getresource for the nouns pluralize() needs: singular and plural
        # come from the game's resource definition, so a formatted count is never missing them.
        from empyre.player import RESOURCES as _defs

        d = dict(_defs.get(name, {}))
        return {"name": name, "price": 0, "singular": d.get("singular", name), "plural": d.get("plural", name), **kwargs}

    player.getresource = dummy_getresource

    rec = {
        "moniker": "test_player",
        "membermoniker": TEST_MEMBER_MONIKER,
        "rank": 0,
        "previousrank": 0,
        "turncount": 0,
        "soldierpromotioncount": 0,
        "combatvictorycount": 0,
        "weatherconditions": 0,
        "beheaded": False,
        "taxrate": 15,
        "training": 1,
        "resources": database.Jsonb({}),
    }
    database.insert(
        test_args,
        "empyre.__player",
        rec,
        primarykey="moniker",
        conn=db_conn,
        commit=True,
    )
    db_conn.commit()
    yield player


@pytest.fixture(scope="function")
def clean_tables(db_conn):
    for table in [
        "empyre.__newsentry",
        "empyre.__colony",
        "empyre.__ship",
        "empyre.__fort",
        "empyre.__island",
        "empyre.__mercs",
    ]:
        try:
            with database.cursor(db_conn) as cur:
                cur.execute(f"delete from {table};")
            db_conn.commit()
        except psycopg.errors.UndefinedTable:
            db_conn.rollback()
    try:
        with database.cursor(db_conn) as cur:
            cur.execute(
                "delete from empyre.__player where moniker = %s", ("test_player",)
            )
        db_conn.commit()
    except psycopg.errors.UndefinedTable:
        db_conn.rollback()
    try:
        with database.cursor(db_conn) as cur:
            cur.execute("delete from empyre.__player;")
        db_conn.commit()
    except psycopg.errors.UndefinedTable:
        db_conn.rollback()
    yield


def pytest_sessionfinish(session, exitstatus):
    """Close the process's cached connection pools once, after the last test.

    bbsengine6 caches one pool per database. ``test_pool`` closes the one it opens, but other code
    paths reuse the cache, and a pool whose worker threads are still running at interpreter exit
    crashes the shutdown with PythonFinalizationError. The session owns the cache, so it closes it.
    """
    database.reset_pool_cache()


@pytest.fixture
def approved_market_stock(test_args, test_pool):
    """Put the barbarian market's stock back to the approved seed before a test that checks it. The market rows stay in place
    (the rehearsal and live rows are the real market); only the stock counts are reset, since earlier tests move them."""
    from bbsengine6 import database
    approved = {"grain": 20000, "horses": 100, "timber": 1000, "spices": 0, "lumber": 0}
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            for item, count in approved.items():
                cur.execute("update shop.__shop_storage set count = %s where shopmoniker = 'market' and itemmoniker = %s",
                            (count, item))
        c.commit()
    yield
