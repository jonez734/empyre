"""The Iron Works has an owner: the shared shop record's ownermoniker (shop.__shop, moniker "ironworks"), null by default."""

import importlib
from pathlib import Path

import pytest
from bbsengine6 import database
from tests.helpers import ensure_test_shop_building

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql" / "__shop.sql"
SHARED_SQL = Path(__file__).resolve().parents[3] / "bbsengine6" / "py" / "src" / "bbsengine6" / "sql" / "shop_shop.sql"
startup = importlib.import_module("empyre.startup.main")


def test_the_shared_shop_record_has_an_owner_column_that_is_null_by_default():
    text = SHARED_SQL.read_text(encoding="utf-8")
    assert "create table if not exists shop.__shop" in text
    assert '"ownermoniker" citext' in text
    assert "references engine.__member(moniker)" in text.replace("\n", " ")
    owner_line = [l for l in text.splitlines() if '"ownermoniker"' in l][0]
    assert "not null" not in owner_line


def test_the_shop_is_created_by_the_install():
    assert "empyre.__shop" in {c for c, _ in startup.CLASSES}


OWNER_PLAYER = "zz_owner_p"
SHOP_NAME = "zz_owner_shop"
SHOP_ACCOUNT = "zz_owner_shop_bank"


def owner_of_ironworks(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select ownermoniker from shop.__shop where moniker = %s", (SHOP_NAME,))
            return cur.fetchone()["ownermoniker"]


@pytest.fixture
def owner_player(test_args, test_pool, monkeypatch):
    from bbsengine6 import bank, database
    from empyre.town.ironworks import service

    monkeypatch.setattr(service, "SHOP", SHOP_NAME)
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from bank.__account where moniker = %s", (SHOP_ACCOUNT,))
            cur.execute("delete from empyre.__player where moniker = %s", (OWNER_PLAYER,))
            cur.execute("delete from engine.__member where moniker = %s", (OWNER_PLAYER,))
            cur.execute("insert into bank.__account (moniker, balance, currency) values (%s, 0, 'coins')",
                        (SHOP_ACCOUNT,))
            cur.execute("insert into empyre.__player (moniker) values (%s) on conflict (moniker) do nothing", (OWNER_PLAYER,))
            cur.execute("insert into engine.__member (moniker, email, loginid, tz, datecreated, credits) "
                        "values (%s, %s, %s, 'UTC', now(), 0) on conflict (moniker) do nothing",
                        (OWNER_PLAYER, "zz_owner_p@empyre.local", OWNER_PLAYER))
            ensure_test_shop_building(test_args, c, SHOP_NAME, SHOP_ACCOUNT,
                                      kind="ironworks", building_location="town", route_location="town",
                                      modulepath="ironworks.main")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from empyre.__player where moniker = %s", (OWNER_PLAYER,))
            cur.execute("delete from engine.__member where moniker = %s", (OWNER_PLAYER,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP_NAME,))
            cur.execute("delete from bank.__account where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()


def test_the_owner_is_null_until_set(owner_player, test_args, test_pool):
    assert owner_of_ironworks(test_args, test_pool) is None


def test_a_sysop_sets_the_owner(owner_player, test_args, test_pool):
    from empyre.town.ironworks import service

    result = service.set_owner(test_args, OWNER_PLAYER, sysop=True, pool=test_pool)
    assert result["success"] is True
    assert owner_of_ironworks(test_args, test_pool) == OWNER_PLAYER
    from empyre.building import get
    with database.connect(test_args, pool=test_pool) as conn:
        record = get(conn, SHOP_NAME)
        assert record is not None and record["ownermoniker"] == OWNER_PLAYER


def test_a_non_sysop_cannot_set_the_owner(owner_player, test_args, test_pool):
    from empyre.town.ironworks import service

    result = service.set_owner(test_args, OWNER_PLAYER, sysop=False, pool=test_pool)
    assert result["success"] is False
    assert owner_of_ironworks(test_args, test_pool) is None
    from empyre.building import get
    with database.connect(test_args, pool=test_pool) as conn:
        record = get(conn, SHOP_NAME)
        assert record is not None and record["ownermoniker"] is None


def test_an_unknown_player_cannot_be_the_owner(owner_player, test_args, test_pool):
    from empyre.town.ironworks import service

    result = service.set_owner(test_args, "zz_no_such_player", sysop=True, pool=test_pool)
    assert result["success"] is False
    assert owner_of_ironworks(test_args, test_pool) is None
