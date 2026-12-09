"""transact() with a shop: the coins and the stock share the caller's connection, and the ledger rows carry the shop.

Runs against zoid6test with scratch rows, removed afterwards. Written before transact() takes shopmoniker, so the first
run fails for the right reason.
"""

import json

import pytest

from bbsengine6 import bank, database

PLAYER = "zz_shopledger_p"
SHOP = "zz_shopledger_shop"
SHOP_ACCOUNT = "zz_shopledger_bank"
ITEM = "zz_shopledger_widget"


class _Stock:
    def __init__(self, moniker):
        self.moniker = moniker

    def lock(self, conn):
        return None

    def check(self, conn, delta):
        return None

    def apply(self, conn, delta):
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (self.moniker,))
            res = dict(cur.fetchone()["resources"] or {})
            res[ITEM] = {"value": int((res.get(ITEM) or {}).get("value") or 0) + int(delta)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s", (json.dumps(res), self.moniker))


@pytest.fixture
def world(test_args, test_pool):
    bank.BankService(test_args).account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({ITEM: {"value": 5}})))
            cur.execute("insert into shop.__shop (moniker, bankaccount, status) values (%s, %s, 'open') "
                        "on conflict (moniker) do nothing", (SHOP, SHOP_ACCOUNT))
        c.commit()
    svc = bank.BankService(test_args)
    svc.account.get_or_create(PLAYER, 0)
    svc.account.get_or_create(SHOP_ACCOUNT, 0)
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 10000 where moniker = %s", (PLAYER,))
            cur.execute("update bank.__account set balance = 0 where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from bank.__transaction where shopmoniker = %s", (SHOP,))
            cur.execute("delete from shop.__shop where moniker = %s", (SHOP,))
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def _core():
    import importlib
    return importlib.import_module("empyre.trade_core")


def _held(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(ITEM) or {}).get("value") or 0)


def _ledger(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select transactiontype, shopmoniker from bank.__transaction "
                        "where shopmoniker = %s order by id", (SHOP,))
            return [(r["transactiontype"], r["shopmoniker"]) for r in cur.fetchall()]


def test_a_shop_buy_writes_purchase_and_sale_rows_tagged_with_the_shop(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = _core().transact(c, test_args, moniker=PLAYER, item=ITEM, count=2, direction="buy", price=100,
                                  fee_percent=0, counterparty=SHOP_ACCOUNT, stock=_Stock(PLAYER), shopmoniker=SHOP)
        assert result["success"] is True
        c.commit()
    assert _ledger(test_args, test_pool) == [("shop_purchase", SHOP), ("shop_sale", SHOP)]


def test_a_shop_sell_writes_the_buyback_rows_tagged_with_the_shop(world, test_args, test_pool):
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 5000 where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        result = _core().transact(c, test_args, moniker=PLAYER, item=ITEM, count=2, direction="sell", price=100,
                                  fee_percent=0, counterparty=SHOP_ACCOUNT, stock=_Stock(PLAYER), shopmoniker=SHOP)
        assert result["success"] is True
        c.commit()
    assert _ledger(test_args, test_pool) == [("shop_buyback", SHOP), ("shop_buyback", SHOP)]


def test_a_refused_shop_sale_leaves_no_ledger_rows_and_no_coins(world, test_args, test_pool):
    """The stock change and the coin moves share the caller's connection: a rollback undoes the lot."""
    with database.connect(test_args, pool=test_pool) as c:
        result = _core().transact(c, test_args, moniker=PLAYER, item=ITEM, count=2, direction="buy", price=100,
                                  fee_percent=0, counterparty=SHOP_ACCOUNT, stock=_Stock(PLAYER), shopmoniker=SHOP)
        assert result["success"] is True
        c.rollback()
    assert _ledger(test_args, test_pool) == []
    assert bank.BankService(test_args).get_balance(PLAYER) == 10000
    assert _held(test_args, test_pool) == 5


def test_a_trade_without_a_shop_writes_no_shop_tag(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        _core().transact(c, test_args, moniker=PLAYER, item=ITEM, count=1, direction="buy", price=50,
                         fee_percent=0, counterparty=SHOP_ACCOUNT, stock=_Stock(PLAYER))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from bank.__transaction t join bank.__account a on a.id = t.accountid "
                        "where a.moniker = %s and t.shopmoniker is not null", (PLAYER,))
            assert cur.fetchone()["n"] == 0
