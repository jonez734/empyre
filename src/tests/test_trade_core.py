"""transact(): the one-transaction core shared by trade() and the Iron Works (handbook/todo/trade-02-core-tests.md).

Written before the core exists. Runs against zoid6test. The player holds scratch resources; the shop uses a scratch
item row in __shop_storage. Every test removes what it created.
"""

import json

import pytest

from bbsengine6 import bank, database

PLAYER = "zz_core_p"
SHOP_ACCOUNT = "zz_core_shop_bank"
ITEM = "zz_core_widget"


class CountingStock:
    """A stock adapter over a plain resource dict on the player row. Records lock, check and apply in order."""

    def __init__(self, moniker, item):
        self.moniker = moniker
        self.item = item
        self.events = []

    def lock(self, conn):
        self.events.append("lock")
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s for update", (self.moniker,))
            cur.fetchone()

    def _current(self, conn):
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (self.moniker,))
            return int((cur.fetchone()["resources"].get(self.item) or {}).get("value") or 0)

    def check(self, conn, delta):
        self.events.append("check")
        have = self._current(conn)
        if have + delta < 0:
            return f"you only have {have} to sell"
        return None

    def apply(self, conn, delta):
        self.events.append("apply")
        with database.cursor(conn) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (self.moniker,))
            res = dict(cur.fetchone()["resources"] or {})
            res[self.item] = {"value": self._current(conn) + int(delta)}
            cur.execute("update empyre.__player set resources = %s where moniker = %s",
                        (json.dumps(res), self.moniker))


@pytest.fixture
def world(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("insert into empyre.__player (moniker, resources) values (%s, %s) "
                        "on conflict (moniker) do update set resources = excluded.resources",
                        (PLAYER, json.dumps({ITEM: {"value": 5}})))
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
            cur.execute("delete from empyre.__player where moniker = %s", (PLAYER,))
            cur.execute("delete from bank.__account where moniker in (%s, %s)", (PLAYER, SHOP_ACCOUNT))
        c.commit()


def _core():
    import importlib
    return importlib.import_module("empyre.trade_core")


def _balance(args, moniker):
    return bank.BankService(args).get_balance(moniker)


def _held(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            return int((cur.fetchone()["resources"].get(ITEM) or {}).get("value") or 0)


def _transact(args, conn, **over):
    kw = dict(moniker=PLAYER, item=ITEM, count=2, direction="buy", price=100, fee_percent=0,
              counterparty=SHOP_ACCOUNT, stock=CountingStock(PLAYER, ITEM))
    kw.update(over)
    return _core().transact(conn, args, **kw)


# ---- buy and sell ----

def test_buy_adds_stock_and_moves_the_total_to_the_counterparty(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=2, direction="buy", price=100)
        c.commit()
    assert result["success"] is True
    assert _held(test_args, test_pool) == 7
    assert _balance(test_args, PLAYER) == 10000 - 200
    assert _balance(test_args, SHOP_ACCOUNT) == 200


def test_sell_removes_stock_and_pays_the_player_from_the_counterparty(world, test_args, test_pool):
    with database.connect(test_args) as c:
        bank.BankService(test_args)
    # the counterparty needs coins to pay a sale
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 5000 where moniker = %s", (SHOP_ACCOUNT,))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=2, direction="sell", price=100)
        c.commit()
    assert result["success"] is True
    assert _held(test_args, test_pool) == 3
    assert _balance(test_args, PLAYER) == 10000 + 200
    assert _balance(test_args, SHOP_ACCOUNT) == 5000 - 200


# ---- fee ----

def test_the_fee_comes_off_the_total_rounded_down_on_buy(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=3, direction="buy", price=2001, fee_percent=10)
        c.commit()
    # total 6003, fee int(6003 * 10 / 100) = 600, the player pays 5403 and the counterparty keeps the fee net of ours
    assert result["success"] is True
    assert _balance(test_args, PLAYER) == 10000 - 5403


def test_a_zero_fee_moves_the_full_total(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        _transact(test_args, c, count=1, direction="buy", price=500, fee_percent=0)
        c.commit()
    assert _balance(test_args, PLAYER) == 10000 - 500


# ---- refusals change nothing ----

def test_a_buy_the_player_cannot_afford_writes_nothing(world, test_args, test_pool):
    with database.connect(test_args) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = 10 where moniker = %s", (PLAYER,))
        c.commit()
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=2, direction="buy", price=100)
    assert result["success"] is False
    assert _held(test_args, test_pool) == 5


def test_a_sell_of_more_than_held_writes_nothing(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=9, direction="sell", price=100)
    assert result["success"] is False
    assert _held(test_args, test_pool) == 5


# ---- one transaction: a refused money call undoes the stock change ----

def test_a_refused_bank_call_rolls_the_stock_change_back(world, test_args, test_pool, monkeypatch):
    core = _core()
    def refuse(*a, **k):
        return {"success": False, "message": "frozen"}
    monkeypatch.setattr(core, "_move", refuse)
    with database.connect(test_args, pool=test_pool) as c:
        result = _transact(test_args, c, count=2, direction="buy", price=100)
        assert result["success"] is False
        c.rollback()
    assert _held(test_args, test_pool) == 5


def test_a_raising_bank_call_propagates_and_rolls_back(world, test_args, test_pool, monkeypatch):
    core = _core()
    def boom(*a, **k):
        raise RuntimeError("bank is down")
    monkeypatch.setattr(core, "_move", boom)
    with database.connect(test_args, pool=test_pool) as c:
        with pytest.raises(RuntimeError):
            _transact(test_args, c, count=2, direction="buy", price=100)
        c.rollback()
    assert _held(test_args, test_pool) == 5


# ---- counterparty and locking ----

def test_the_counterparty_is_the_account_passed_in(world, test_args, test_pool):
    other = SHOP_ACCOUNT + "_alt"
    bank.BankService(test_args).account.get_or_create(other, 0)
    try:
        with database.connect(test_args, pool=test_pool) as c:
            _transact(test_args, c, count=1, direction="buy", price=300, counterparty=other)
            c.commit()
        assert _balance(test_args, other) == 300
        assert _balance(test_args, SHOP_ACCOUNT) == 0
    finally:
        with database.connect(test_args, pool=test_pool) as c:
            with database.cursor(c) as cur:
                cur.execute("delete from bank.__account where moniker = %s", (other,))
            c.commit()


def test_the_stock_is_locked_before_it_is_read(world, test_args, test_pool):
    stock = CountingStock(PLAYER, ITEM)
    with database.connect(test_args, pool=test_pool) as c:
        _transact(test_args, c, count=1, direction="buy", price=100, stock=stock)
        c.commit()
    assert stock.events[:2] == ["lock", "check"]


def test_player_resource_stock_preserves_other_jsonb_resource_data(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute(
                "update empyre.__player set resources = %s where moniker = %s",
                (json.dumps({ITEM: {"value": 5}, "cannonballs": {"value": 6, "singular": "cannonball"}}), PLAYER),
            )
        c.commit()

    stock = _core().PlayerResourceStock(PLAYER, "cannonballs")
    with database.connect(test_args, pool=test_pool) as c:
        stock.lock(c)
        assert stock.value == 6
        assert stock.check(c, -7) == "you only have 6 cannonballs"
        stock.apply(c, -2)
        c.commit()

    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select resources from empyre.__player where moniker = %s", (PLAYER,))
            resources = cur.fetchone()["resources"]
    assert resources["cannonballs"] == {"value": 4, "singular": "cannonball"}
    assert resources[ITEM] == {"value": 5}


# ---- the core does not print, and does not commit ----

def test_the_core_does_not_commit_on_the_callers_connection(world, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        _transact(test_args, c, count=2, direction="buy", price=100)
        c.rollback()
    assert _held(test_args, test_pool) == 5
