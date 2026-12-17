"""The sawmill's production step (handbook/todo/sawmill.md, step 7): buy the recipe's logs from the market with the sawmill's
account, and add its lumber to the market's storage, in one transaction.

Runs against zoid6test with scratch rows, removed afterwards. Each refusal leaves the account and both stock rows unchanged.
"""

import pytest

from bbsengine6 import bank, database
from bbsengine6.shop.items import ensure_items
from tests.helpers import ensure_test_shop_building

SAWMILL = "zz_sawmill_produce_test"
MARKET = "zz_sawmill_market_shop"
MARKET_ACCOUNT = "zz_sawmill_market_bank"


@pytest.fixture
def world(test_args, test_pool, monkeypatch):
    """A scratch Market shop and sawmill account; no installed accounts or stock are changed."""
    service = bank.BankService(test_args)
    with database.connect(test_args, pool=test_pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (MARKET,))
            cur.execute("delete from shop.__shop where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__building where moniker = %s", (MARKET,))
            cur.execute("delete from bank.__transaction where accountid in "
                        "(select id from bank.__account where moniker in (%s, %s))", (SAWMILL, MARKET_ACCOUNT))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (SAWMILL, MARKET_ACCOUNT))
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
        conn.commit()
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into bank.__account (moniker, balance, currency) values (%s, 1000, 'coins')",
                        (SAWMILL,))
            cur.execute("insert into empyre.__building (moniker, kind, location, bankaccount) "
                        "values (%s, 'sawmill', 'mainland', %s)", (SAWMILL, SAWMILL))
            cur.execute("insert into bank.__account (moniker, balance, currency) values (%s, 0, 'coins')",
                        (MARKET_ACCOUNT,))
        ensure_test_shop_building(test_args, c, MARKET, MARKET_ACCOUNT,
                                  kind="market", building_location="town", route_location="town",
                                  modulepath="market.main")
        ensure_items(test_args, c, MARKET, {
            "timber": {"price": 25, "buyprice": 12, "stock": 1000},
            "lumber": {"price": 60, "buyprice": 30, "stock": 0},
        })
        c.commit()
    from empyre import sawmill
    monkeypatch.setattr(sawmill, "MARKET", MARKET)
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (MARKET,))
            cur.execute("delete from shop.__shop where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__building where moniker = %s", (MARKET,))
            cur.execute("delete from empyre.__building where moniker = %s", (SAWMILL,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (SAWMILL, MARKET_ACCOUNT))
        c.commit()


def _balance(test_args, test_pool, moniker):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select balance from bank.__account where moniker = %s", (moniker,))
            return int(cur.fetchone()["balance"])


def _stock(test_args, test_pool, item):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker=%s and itemmoniker=%s",
                        (MARKET, item))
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
    _set(test_args, test_pool, "update shop.__shop_storage set count = 1 where shopmoniker=%s and itemmoniker='timber'",
         (MARKET,))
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
    _set(test_args, test_pool, "delete from shop.__shop_storage where shopmoniker=%s and itemmoniker='lumber'", (MARKET,))
    try:
        timber = _stock(test_args, test_pool, "timber")
        coins = _balance(test_args, test_pool, SAWMILL)
        result = sawmill.produce(test_args, SAWMILL, pool=test_pool)
        assert result["success"] is False
        assert _stock(test_args, test_pool, "timber") == timber
        assert _balance(test_args, test_pool, SAWMILL) == coins
    finally:
        _set(test_args, test_pool,
             "insert into shop.__shop_storage (shopmoniker, itemmoniker, count) values (%s,'lumber',0) "
             "on conflict do nothing", (MARKET,))


def test_both_ledger_rows_are_tagged_with_the_market(world, test_args, test_pool):
    from empyre import sawmill
    sawmill.produce(test_args, SAWMILL, pool=test_pool)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select transactiontype, shopmoniker from bank.__transaction where shopmoniker = %s "
                        "and transactiontype in ('shop_purchase','shop_sale') order by id desc limit 2", (MARKET,))
            rows = cur.fetchall()
    assert {r["transactiontype"] for r in rows} == {"shop_purchase", "shop_sale"}
    assert all(r["shopmoniker"] == MARKET for r in rows)


def test_sawmill_purchase_uses_the_configured_trade_fee(world, test_args, test_pool, monkeypatch):
    from empyre import sawmill

    market_before = _balance(test_args, test_pool, MARKET_ACCOUNT)
    sawmill_before = _balance(test_args, test_pool, SAWMILL)
    monkeypatch.setattr(sawmill.trade_config, "fee_percent", lambda: 10)

    result = sawmill.produce(test_args, SAWMILL, pool=test_pool)

    assert result["success"] is True
    assert result["cost"] == 45  # 2 logs x 25 coins, less the 10% fee.
    assert _balance(test_args, test_pool, SAWMILL) == sawmill_before - 45
    assert _balance(test_args, test_pool, MARKET_ACCOUNT) == market_before + 45


def test_recipe_stock_rows_are_locked_before_the_first_bank_transaction():
    from unittest.mock import MagicMock, patch

    from empyre import sawmill

    events = []
    conn = MagicMock()

    def lock(_conn, shop, item):
        events.append(("lock", shop, item))

    def transact(*_args, **_kwargs):
        events.append(("transaction",))
        return {"success": True, "message": "ok"}

    with patch.object(sawmill.database, "connect") as connect, \
            patch.object(sawmill.buildings, "recipe", return_value={"input": {"timber": 2}, "output": {"lumber": 1}}), \
            patch.object(sawmill.building_service, "get", return_value={"bankaccount": SAWMILL}), \
            patch.object(sawmill.building_service, "bank_account", return_value="barbarians_bank"), \
            patch.object(sawmill.building_service, "shop_consistency_error", return_value=None), \
            patch.object(sawmill.shop_stock, "lock", side_effect=lock), \
            patch.object(sawmill.shop_stock, "apply", side_effect=lambda *_, **__: events.append(("apply",))), \
            patch.object(sawmill.trade_core, "transact", side_effect=transact):
        connect.return_value.__enter__.return_value = conn
        result = sawmill.produce(MagicMock(), SAWMILL)

    assert result["success"] is True
    assert events[:2] == [("lock", "market", "lumber"), ("lock", "market", "timber")]
    assert events.index(("transaction",)) > 1
