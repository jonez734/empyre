"""empyre.__history: a generic per-turn history table (long format) with a display view and a pivot view.

Schema tests read src/empyre/sql/history.sql. Behaviour tests run against zoid6test; they apply the SQL and use a
scratch subject so no real island or player row is touched.
"""

from pathlib import Path

import pytest

from bbsengine6 import database

SQL_PATH = Path(__file__).resolve().parents[1] / "empyre" / "sql" / "__history.sql"
VIEW_PATH = Path(__file__).resolve().parents[1] / "empyre" / "sql" / "history.sql"
SUBJECT = "zz_history_test"
TURN_A = "2026-01-01 00:00:00+00"
TURN_B = "2026-01-02 00:00:00+00"


def sql_text():
    return SQL_PATH.read_text(encoding="utf-8")


def test_history_sql_file_exists():
    assert SQL_PATH.exists(), "src/empyre/sql/history.sql must exist"


def test_history_table_has_the_generic_key():
    sql = sql_text()
    assert "create table if not exists empyre.__history" in sql
    assert "subjecttype" in sql and "subjectkey" in sql
    assert "turnts" in sql and "metric" in sql
    assert "unique (subjecttype, subjectkey, turnts, metric)" in sql


def test_history_is_long_format_not_per_metric_columns():
    sql = sql_text()
    for metric in ("births", "natural_deaths", "captured", "colony"):
        assert f"{metric} bigint" not in sql, "a metric must be a row, not a column"


def test_history_views_are_defined_with_grants():
    sql = sql_text()
    views = VIEW_PATH.read_text(encoding="utf-8")
    assert "create or replace view empyre.history as" in views
    assert "create view empyre.history_turn as" in views
    assert "grant select on empyre.history to term, web, sysop" in views
    assert "grant select on empyre.__history to term, web, sysop" in sql


def test_history_is_installed_by_startup():
    startup = __import__("importlib").import_module("empyre.startup.main")

    classes = [c for c, _ in startup.CLASSES]
    assert "empyre.__history" in classes
    assert "empyre.history" in classes
    assert "empyre.history_turn" in classes


@pytest.fixture
def conn(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(open(SQL_PATH, encoding="utf-8").read())
        c.commit()
        yield c
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__history where subjectkey = %s", (SUBJECT,))
        c.commit()


def write(cur, metric, value, turn=TURN_A, subject=SUBJECT, subjecttype="island"):
    cur.execute(
        """
        insert into empyre.__history (subjecttype, subjectkey, turnts, metric, value)
        values (%s, %s, %s, %s, %s)
        on conflict (subjecttype, subjectkey, turnts, metric)
        do update set value = excluded.value, datecreated = now()
        """,
        (subjecttype, subject, turn, metric, value),
    )


def test_upsert_replaces_the_value_for_the_same_turn(conn):
    with database.cursor(conn) as cur:
        write(cur, "births", 10)
        write(cur, "births", 25)
        cur.execute(
            "select count(*) as n, max(value) as v from empyre.__history where subjectkey = %s and metric = 'births'",
            (SUBJECT,),
        )
        row = cur.fetchone()
    assert row["n"] == 1
    assert int(row["v"]) == 25


def test_pivot_gives_one_row_per_turn_with_each_metric_in_its_column(conn):
    with database.cursor(conn) as cur:
        write(cur, "births", 4)
        write(cur, "natural_deaths", 2)
        write(cur, "captured", 7)
        cur.execute(
            "select births, natural_deaths, captured, colony from empyre.history_turn "
            "where subjectkey = %s and turnts = %s",
            (SUBJECT, TURN_A),
        )
        row = cur.fetchone()
    got = (int(row["births"]), int(row["natural_deaths"]), int(row["captured"]), int(row["colony"]))
    assert got == (4, 2, 7, 0), "absent metrics read as zero"


def test_pivot_separates_turns(conn):
    with database.cursor(conn) as cur:
        write(cur, "births", 1, turn=TURN_A)
        write(cur, "births", 9, turn=TURN_B)
        cur.execute(
            "select count(*) as n from empyre.history_turn where subjectkey = %s",
            (SUBJECT,),
        )
        assert cur.fetchone()["n"] == 2


def test_display_view_has_local_datecreated(conn):
    # The view converts datecreated with the matching member's tz (empyre.island does the same). With no member row for
    # the login, the conversion is NULL; the column must still exist and the raw datecreated must still be there.
    with database.cursor(conn) as cur:
        write(cur, "births", 3)
        cur.execute(
            "select datecreated, datecreatedlocal from empyre.history where subjectkey = %s", (SUBJECT,)
        )
        row = cur.fetchone()
    assert row["datecreated"] is not None
    assert "datecreatedlocal" in row
