"""Per-game member roles: empyre_member and casino_member, granted to what a playing member needs.

Runs against the test database (zoid6test) and skips when it is unreachable. Each role is NOLOGIN; members join
it at provisioning. These tests check the roles exist and carry the grants the game paths need.
"""

import argparse

import pytest
from bbsengine6 import database

DBNAME = "zoid6test"


@pytest.fixture
def conn():
    args = argparse.Namespace(databasename=DBNAME, databasehost="localhost", databaseport=5432,
                              databaseuser=None, databasepassword=None, debug=False)
    try:
        pool = database.getpool(args, dbname=DBNAME)
        with database.connect(args, pool=pool) as c:
            yield c
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"no test database: {exc}")


def _has(conn, role, obj, priv):
    with conn.cursor() as cur:
        cur.execute("select has_table_privilege(%s, %s, %s)", (role, obj, priv))
        return cur.fetchone()[0]


def _role_exists(conn, role):
    with conn.cursor() as cur:
        cur.execute("select exists(select 1 from pg_roles where rolname = %s)", (role,))
        return cur.fetchone()[0]


def _require_relations(conn, *relations):
    """Skip cross-project assertions when that project's schema is not installed here."""
    with conn.cursor() as cur:
        missing = []
        for relation in relations:
            cur.execute("select to_regclass(%s)", (relation,))
            if cur.fetchone()[0] is None:
                missing.append(relation)
    if missing:
        pytest.skip(f"required relations are not installed: {', '.join(missing)}")


def test_empyre_member_role_exists_and_cannot_log_in(conn):
    assert _role_exists(conn, "empyre_member")
    with conn.cursor() as cur:
        cur.execute("select rolcanlogin from pg_roles where rolname = 'empyre_member'")
        assert cur.fetchone()[0] is False


def test_empyre_member_can_read_the_player_view_and_write_its_base_table(conn):
    assert _has(conn, "empyre_member", "empyre.player", "SELECT")
    assert _has(conn, "empyre_member", "empyre.__player", "INSERT")
    assert _has(conn, "empyre_member", "empyre.__player", "UPDATE")


def test_empyre_member_cannot_reach_the_casino_bank(conn):
    _require_relations(conn, "casino.__bank_player", "casino.__banktransaction")
    assert not _has(conn, "empyre_member", "casino.__bank_player", "INSERT")
    assert not _has(conn, "empyre_member", "casino.__banktransaction", "INSERT")


def test_casino_member_role_exists_and_cannot_log_in(conn):
    assert _role_exists(conn, "casino_member")
    with conn.cursor() as cur:
        cur.execute("select rolcanlogin from pg_roles where rolname = 'casino_member'")
        assert cur.fetchone()[0] is False


def test_casino_member_can_play_and_cannot_reach_empyre(conn):
    _require_relations(conn, "casino.__player", "casino.__bank_player")
    assert _has(conn, "casino_member", "casino.__player", "INSERT")
    assert _has(conn, "casino_member", "casino.__bank_player", "INSERT")
    assert not _has(conn, "casino_member", "empyre.__player", "INSERT")
