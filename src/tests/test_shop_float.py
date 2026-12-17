"""A shop's one-time float from empyre_bank (handbook/todo/shop-float.md).

The config is shops.<shop>.float in empyre.json, default 1000. The seed debits empyre_bank and credits the shop's account in
one transaction, and writes a shop_float ledger row. A shop already seeded is left alone; a short empyre_bank writes nothing.
Runs against zoid6test with scratch rows, removed afterwards.
"""

import json

import pytest

from bbsengine6 import bank, database
from empyre import shop_float
from tests.helpers import ensure_test_shop_building

SHOP = "zz_float_shop"
ACCOUNT = "zz_float_acct"


def _cfg(tmp_path, data):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_the_float_defaults_to_a_thousand(tmp_path):
    assert shop_float.float_for("market", _cfg(tmp_path, {})) == 1000


def test_the_float_is_read_per_shop_from_config(tmp_path):
    cfg = _cfg(tmp_path, {"shops": {"market": {"float": 250}}})
    assert shop_float.float_for("market", cfg) == 250
    assert shop_float.float_for("ironworks", cfg) == 1000


def test_a_missing_file_uses_the_default(tmp_path):
    assert shop_float.float_for("market", tmp_path / "absent.json") == 1000


@pytest.fixture
def shop(test_args, test_pool):
    bank.BankService(test_args).account.get_or_create("empyre_bank", 0)
    bank.BankService(test_args).account.get_or_create(ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 100000, currency = 'coins' where moniker = 'empyre_bank'")
            cur.execute("update bank.__account set balance = 0, currency = 'coins' where moniker = %s", (ACCOUNT,))
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP,))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        ensure_test_shop_building(test_args, c, SHOP, ACCOUNT, kind="test-shop",
                                  building_location="town", route_location="town", modulepath="test.main")
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP,))
            cur.execute("delete from empyre.__building where moniker = %s", (SHOP,))
            cur.execute("delete from bank.__account where moniker = %s", (ACCOUNT,))
        c.commit()


def _bal(test_args, test_pool, moniker):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select balance from bank.__account where moniker = %s", (moniker,))
            return int(cur.fetchone()["balance"])


def test_the_first_seed_debits_the_pool_and_credits_the_shop(shop, test_args, test_pool, tmp_path):
    cfg = _cfg(tmp_path, {"shops": {SHOP: {"float": 500}}})
    result = shop_float.create_shop_float(test_args, SHOP, pool=test_pool, config=cfg)
    assert result["success"] is True
    assert _bal(test_args, test_pool, ACCOUNT) == 500
    assert _bal(test_args, test_pool, "empyre_bank") == 100000 - 500


def test_a_rerun_changes_nothing(shop, test_args, test_pool, tmp_path):
    cfg = _cfg(tmp_path, {"shops": {SHOP: {"float": 500}}})
    shop_float.create_shop_float(test_args, SHOP, pool=test_pool, config=cfg)
    result = shop_float.create_shop_float(test_args, SHOP, pool=test_pool, config=cfg)
    assert result["success"] is True
    assert _bal(test_args, test_pool, ACCOUNT) == 500
    assert _bal(test_args, test_pool, "empyre_bank") == 100000 - 500


def test_a_short_pool_is_refused_and_nothing_is_written(shop, test_args, test_pool, tmp_path):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 10 where moniker = 'empyre_bank'")
        c.commit()
    cfg = _cfg(tmp_path, {"shops": {SHOP: {"float": 500}}})
    result = shop_float.create_shop_float(test_args, SHOP, pool=test_pool, config=cfg)
    assert result["success"] is False
    assert _bal(test_args, test_pool, "empyre_bank") == 10
    assert _bal(test_args, test_pool, ACCOUNT) == 0
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from bank.__transaction where shopmoniker = %s", (SHOP,))
            assert cur.fetchone()["n"] == 0


def test_an_unknown_shop_is_refused_and_nothing_is_written(test_args, test_pool, tmp_path):
    result = shop_float.create_shop_float(test_args, "zz_no_such_shop", pool=test_pool, config=_cfg(tmp_path, {}))
    assert result["success"] is False
