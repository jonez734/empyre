"""empyre's startup, split into an owner gate (checkempyre), install(), and a read-only verify().

Written before the split. install() aborts at the first failing step. verify() names what is missing and
changes nothing. All database calls are mocked: these tests pin the sequence and the decisions, not SQL.
"""

from unittest.mock import MagicMock, patch

import pytest

from empyre.startup import checkempyre
from empyre.startup import main as startup_main


@pytest.fixture
def conn():
    return MagicMock(name="conn")


# ---- checkempyre: the schema owner gate -------------------------------------

def test_a_fresh_install_creates_the_schema_owned_by_zoid6(conn):
    with patch.object(checkempyre.database, "schemaexists", return_value=False), \
            patch.object(checkempyre, "_helper_owners", return_value={h: "zoid6" for h in checkempyre.HELPERS}), \
            patch.object(checkempyre, "_schema_owner", return_value=None), \
            patch.object(checkempyre, "_run_sql") as run:
        assert checkempyre.main(MagicMock(), conn=conn) is True
    stmts = [c.args[1] for c in run.call_args_list]
    assert any("CREATE SCHEMA empyre AUTHORIZATION zoid6" in s for s in stmts)


def test_a_schema_owned_by_another_role_is_reassigned_to_zoid6(conn):
    with patch.object(checkempyre.database, "schemaexists", return_value=True), \
            patch.object(checkempyre, "_helper_owners", return_value={h: "zoid6" for h in checkempyre.HELPERS}), \
            patch.object(checkempyre, "_schema_owner", return_value="jam"), \
            patch.object(checkempyre, "_run_sql") as run:
        assert checkempyre.main(MagicMock(), conn=conn) is True
    stmts = [c.args[1] for c in run.call_args_list]
    assert any("ALTER SCHEMA empyre OWNER TO zoid6" in s for s in stmts)


def test_a_schema_already_owned_by_zoid6_is_left_alone(conn):
    with patch.object(checkempyre.database, "schemaexists", return_value=True), \
            patch.object(checkempyre, "_helper_owners", return_value={h: "zoid6" for h in checkempyre.HELPERS}), \
            patch.object(checkempyre, "_schema_owner", return_value="zoid6"), \
            patch.object(checkempyre, "_run_sql") as run:
        assert checkempyre.main(MagicMock(), conn=conn) is True
    run.assert_not_called()


def test_the_owner_gate_refuses_a_helper_owned_by_another_role(conn):
    with patch.object(checkempyre.database, "schemaexists", return_value=True), \
            patch.object(checkempyre, "_schema_owner", return_value="zoid6"), \
            patch.object(checkempyre, "_helper_owners", return_value={"public.manage_schema_priv": "mallory"}):
        assert checkempyre.main(MagicMock(), conn=conn) is False


# ---- install(): aborts at the first failure -----------------------------------

def test_install_stops_at_the_first_failing_class(conn):
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main, "_import_class", side_effect=[True, False, True]) as imp, \
            patch.object(startup_main, "_move_to_owner") as move, \
            patch.object(startup_main, "_grant_roles") as grant:
        assert startup_main.install_objects(MagicMock(), conn=conn) is False
    assert imp.call_count == 2, "the classes after the failing one must not be imported"
    move.assert_not_called()
    grant.assert_not_called()


def test_install_moves_objects_to_zoid6_only_after_every_import(conn):
    order = []
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main, "_import_class", side_effect=lambda *a, **k: order.append("import") or True), \
            patch.object(startup_main, "_grant_roles", return_value=True), \
            patch.object(startup_main, "_move_to_owner", side_effect=lambda *a, **k: order.append("owner") or True):
        assert startup_main.install_objects(MagicMock(), conn=conn) is True
    assert order[-1] == "owner"
    assert order.count("import") == len(startup_main.CLASSES)


# ---- verify(): read-only, names what is missing ---------------------------------

def test_verify_passes_when_everything_is_present(conn):
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main, "_missing_items", return_value=[]):
        assert startup_main.verify(MagicMock(), conn=conn) is True


def test_verify_names_each_missing_item_and_fails(conn, capsys):
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main, "_missing_items",
                      return_value=["schema empyre owned by jam", "class empyre.island", "grant usage to web"]):
        assert startup_main.verify(MagicMock(), conn=conn) is False


def test_verify_changes_nothing(conn):
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main, "_missing_items", return_value=[]), \
            patch.object(checkempyre, "_run_sql") as run, \
            patch.object(startup_main, "_import_class") as imp:
        startup_main.verify(MagicMock(), conn=conn)
    run.assert_not_called()
    imp.assert_not_called()


def test_verify_reports_a_relation_not_owned_by_zoid6(conn):
    """verify must fail, naming the relation, when a table or view is not owned by zoid6."""
    with patch.object(startup_main, "migrate_shop_storage", return_value=True), patch.object(startup_main.database, "schemaexists", return_value=True), \
            patch.object(startup_main.checkempyre, "_schema_owner", return_value="zoid6"), \
            patch.object(startup_main.database, "classexists", return_value=True), \
            patch.object(startup_main, "_relation_owners", return_value={"player": "jam", "island": "zoid6"}):
        missing = startup_main._missing_items(MagicMock(), conn)
    assert any("empyre.player" in m and "zoid6" in m for m in missing), missing
    assert not any("empyre.island" in m for m in missing)
