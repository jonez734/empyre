"""The sawmill's production step (handbook/todo/sawmill.md, step 7): buy the recipe's logs from the market with the sawmill's
account, and add its lumber to the market's storage, in one transaction.

Runs against zoid6test with scratch rows, removed afterwards. Each refusal leaves the account and both stock rows unchanged.
"""

import pytest

from bbsengine6 import bank, database
from empyre import bank_install, buildings
from empyre.market import seed as market_seed

SAWMILL = "sawmill_mainland_1"


@pytest.fixture
def world(test_args, test_pool):
    """A market seeded from the approved values, and a sawmill funded from a pool that starts well above the seed."""
    bank.BankService(test_args).account.get_or_create("zoid6_bank", 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 1000000 where moniker = 'zoid6_bank'")
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
            cur.execute("delete from bank.__transaction where accountid in (select id from bank.__account where moniker = %s)", (SAWMILL,))
            cur.execute("delete from bank.__account where moniker = %s", (SAWMILL,))
        c.commit()
    market_seed.create_market(test_args)
    bank_install.create_sawmill(test_args, pool=test_pool)
    # Each test starts from the approved stock, whatever an earlier test did to it.
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update shop.__shop_storage set count = 20000 where shopmoniker='market' and itemmoniker='grain'")
            cur.execute("update shop.__shop_storage set count = 1000 where shopmoniker='market' and itemmoniker='timber'")
            cur.execute("update shop.__shop_storage set count = 0 where shopmoniker='market' and itemmoniker='lumber'")
            cur.execute("update bank.__account set balance = 1000 where moniker = %s", (SAWMILL,))
        c.commit()
    yield


def _balance(test_args, test_pool, moniker):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select balance from bank.__account where moniker = %s", (moniker,))
            return int(cur.fetchone()["balance"])


def _stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker='market' and itemmoniker=%s", (item,))
            return int(cur.fetchone()["count"])


def _set(test_args, test_pool, sql, params=()):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(sql, params)
        c.commit()


def test_a_run_buys_two_logs_and_adds_one_board(world, test_args, test_pool):
    from empyre import buildings as b
    from empyre import sawmill
    timber_before = _stock(test_args, test_pool, "timber")
    lumber_before = _stock(test_args, test_pool, "lumber")
    sawmill_before = _balance(test_args, test_pool, SAWMILL)
    result = sawmill.produce(test_args, SAWMILL, pool=test_pool)
    assert result["success"] is True
    assert _stock(test_args, test_pool, "timber") == timber_before - 2
    assert _stock(test_args, test_pool, "lumber") == lumber_before + 1
    price = 2 * 25  # two logs at the market's price
    assert _balance(test_args, test_pool, SAWMILL) == sawmill_before - price


def test_the_recipe_comes_from_config(world, test_args, test_pool, tmp_path):
    import json
    from empyre import sawmill
    cfg = tmp_path / "empyre.json"
    cfg.write_text(json.dumps({"buildings": {"sawmill": {"input": {"timber": 4}, "output": {"lumber": 1}}}}), encoding="utf-8")
    before = _stock(test_args, test_pool, "timber")
    result = sawmill.produce(test_args, SAWMILL, pool=test_pool, config=cfg)
    assert result["success"] is True
    assert _stock(test_args, test_pool, "timber") == before - 4


def test_too_little_timber_in_the_market_is_refused_and_nothing_changes(world, test_args, test_pool):
    from empyre import sawmill
    _set(test_args, test_pool, "update shop.__shop_storage set count = 1 where shopmoniker='market' and itemmoniker='timber'")
    coins = _balance(test_args, test_pool, SAWMILL)
    lumber = _stock(test_args, test_pool, "lumber")
    result = sawmill.produce(test_args, SAWMILL, pool=test_pool)
    assert result["success"] is False
    assert _stock(test_args, test_pool, "timber") == 1
    assert _stock(test_args, test_pool, "lumber") == lumber
    assert _balance(test_args, test_pool, SAWMILL) == coins


def test_a_sawmill_short_of_coins_is_refused_and_nothing_changes(world, test_args, test_pool):
    from empyre import sawmill
    _set(test_args, test_pool, "update bank.__account set balance = 1 where moniker = %s", (SAWMILL,))
    timber = _stock(test_args, test_pool, "timber")
    lumber = _stock(test_args, test_pool, "lumber")
    result = sawmill.produce(test_args, SAWMILL, pool=test_pool)
    assert result["success"] is False
    assert _balance(test_args, test_pool, SAWMILL) == 1
    assert _stock(test_args, test_pool, "timber") == timber
    assert _stock(test_args, test_pool, "lumber") == lumber


def test_a_market_without_a_lumber_row_is_refused_and_nothing_changes(world, test_args, test_pool):
    from empyre import sawmill
    _set(test_args, test_pool, "delete from shop.__shop_storage where shopmoniker='market' and itemmoniker='lumber'")
    try:
        timber = _stock(test_args, test_pool, "timber")
        coins = _balance(test_args, test_pool, SAWMILL)
        result = sawmill.produce(test_args, SAWMILL, pool=test_pool)
        assert result["success"] is False
        assert _stock(test_args, test_pool, "timber") == timber
        assert _balance(test_args, test_pool, SAWMILL) == coins
    finally:
        _set(test_args, test_pool,
             "insert into shop.__shop_storage (shopmoniker, itemmoniker, count) values ('market','lumber',0) "
             "on conflict do nothing")


def test_both_ledger_rows_are_tagged_with_the_market(world, test_args, test_pool):
    from empyre import sawmill
    sawmill.produce(test_args, SAWMILL, pool=test_pool)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select transactiontype, shopmoniker from bank.__transaction where shopmoniker = 'market' "
                        "and transactiontype in ('shop_purchase','shop_sale') order by id desc limit 2")
            rows = cur.fetchall()
    assert {r["transactiontype"] for r in rows} == {"shop_purchase", "shop_sale"}
    assert all(r["shopmoniker"] == "market" for r in rows)
