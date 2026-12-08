"""The Iron Works has an owner: a single player moniker, null by default (empyre.__ironworks_shop, one row)."""

import importlib
from pathlib import Path

import pytest

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql" / "__ironworks_shop.sql"
startup = importlib.import_module("empyre.startup.main")


def test_the_shop_table_has_an_owner_column_that_is_null_by_default():
    text = SQL.read_text(encoding="utf-8")
    assert "create table if not exists empyre.__ironworks_shop" in text
    assert '"owner" citext' in text
    assert "references empyre.__player(moniker)" in text.replace("\n", " ")
    shop = text.split("create table if not exists empyre.__ironworks_shop", 1)[1].split(");", 1)[0]
    assert "not null" not in shop.split('"owner"', 1)[1].split(",", 1)[0]


def test_the_shop_table_is_created_by_the_install():
    assert ("empyre.__ironworks_shop" in {c for c, _ in startup.CLASSES})


def test_the_owner_is_a_single_row_table():
    text = SQL.read_text(encoding="utf-8")
    assert 'check ("id" = 1)' in text
    assert "insert into empyre.__ironworks_shop" in text



OWNER_PLAYER = "zz_owner_p"


def owner_row(test_args, test_pool):
    from bbsengine6 import database

    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select owner from empyre.__ironworks_shop where id = 1")
            return cur.fetchone()["owner"]


@pytest.fixture
def owner_player(test_args, test_pool):
    from bbsengine6 import database

    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker) values (%s) on conflict (moniker) do nothing", (OWNER_PLAYER,))
            cur.execute("update empyre.__ironworks_shop set owner = null where id = 1")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update empyre.__ironworks_shop set owner = null where id = 1")
            cur.execute("delete from empyre.__player where moniker = %s", (OWNER_PLAYER,))
        c.commit()


def test_the_owner_is_null_until_set(owner_player, test_args, test_pool):
    assert owner_row(test_args, test_pool) is None


def test_a_sysop_sets_the_owner(owner_player, test_args, test_pool):
    from empyre.town import cannonball_db

    result = cannonball_db.set_owner(test_args, OWNER_PLAYER, sysop=True, pool=test_pool)
    assert result["success"] is True
    assert owner_row(test_args, test_pool) == OWNER_PLAYER


def test_a_non_sysop_cannot_set_the_owner(owner_player, test_args, test_pool):
    from empyre.town import cannonball_db

    result = cannonball_db.set_owner(test_args, OWNER_PLAYER, sysop=False, pool=test_pool)
    assert result["success"] is False
    assert owner_row(test_args, test_pool) is None


def test_an_unknown_player_cannot_be_the_owner(owner_player, test_args, test_pool):
    from empyre.town import cannonball_db

    result = cannonball_db.set_owner(test_args, "zz_no_such_player", sysop=True, pool=test_pool)
    assert result["success"] is False
    assert owner_row(test_args, test_pool) is None
