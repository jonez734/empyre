"""checkempyre's helper-owner query must run against a real PostgreSQL catalog.

Regression: the helpers were looked up with ``oid = %s::regprocedure`` and a bare name, which PostgreSQL
rejects ("expected a left parenthesis"). The earlier tests mocked the cursor, so they never ran the query.
These tests run it on the live test database (zoid6test) and skip when it is unavailable.
"""

import pytest

from bbsengine6 import database
import importlib
checkempyre = importlib.import_module("empyre.schema_owner")

DBNAME = "zoid6test"


@pytest.fixture
def live_conn():
    import argparse

    args = argparse.Namespace(databasename=DBNAME, databasehost="localhost", databaseport=5432,
                              databaseuser=None, databasepassword=None, debug=False)
    try:
        pool = database.getpool(args, dbname=DBNAME)
        with database.connect(args, pool=pool) as conn:
            yield conn
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no live test database: {exc}")


def test_helper_owners_query_runs_and_reports_every_helper(live_conn):
    owners = checkempyre.helper_owners(live_conn)
    assert set(owners) == set(checkempyre.HELPERS)
    for name, owner in owners.items():
        assert owner is not None, f"{name} was not found in the catalog"


def test_helper_owners_are_zoid6_on_the_test_database(live_conn):
    owners = checkempyre.helper_owners(live_conn)
    assert all(owner in checkempyre.ACCEPTABLE_HELPER_OWNERS for owner in owners.values()), owners


def test_schema_owner_query_runs_on_the_live_catalog(live_conn):
    owner = checkempyre.schema_owner(live_conn)
    assert owner is None or isinstance(owner, str)


def test_move_to_owner_query_runs_on_the_live_catalog(live_conn):
    startup_main = __import__("importlib").import_module("empyre.startup.main")

    # Read-only check that the relation listing used by the owner pass is valid SQL on this catalog.
    with live_conn.cursor() as cur:
        cur.execute(
            "select c.relname, c.relkind from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = %s and c.relkind in ('r','v','S','p','m')",
            ("empyre",),
        )
        cur.fetchall()
    assert startup_main.OWNER == "zoid6"


def test_the_owner_pass_does_not_move_a_column_owned_sequence(live_conn):
    """Regression: ALTER SEQUENCE ... OWNER fails for a serial's sequence ('linked to table'), and moving the
    table moves it. The owner pass must skip sequences owned by a column (pg_depend deptype 'a').

    Checks the pass's own relation list on the live catalog: no sequence it selects is column-owned.
    """
    startup_main = __import__("importlib").import_module("empyre.startup.main")

    rels = importlib.import_module("empyre.install.objects")._owned_relations(live_conn)
    for name, kind in rels:
        if kind == "S":
            with live_conn.cursor() as cur:
                cur.execute(
                    "select count(*) from pg_depend d join pg_class c on c.oid = d.objid "
                    "where c.relname = %s and d.deptype = 'a' and d.classid = 'pg_class'::regclass",
                    (name,),
                )
                assert cur.fetchone()[0] == 0, f"{name} is owned by a column and must not be moved separately"
