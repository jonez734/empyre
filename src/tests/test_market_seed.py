"""The market shop is seeded from player.RESOURCES (prices) and empyre.json (stock). Owner null, account barbarians_bank.

Items carry no hotkey: a key is menu UI, not shared item data. Runs against zoid6test; every row it writes is removed afterwards.
"""

import pytest

from empyre.market import seed as market_seed
from bbsengine6 import database

MARKET = "market"
ITEMS = ("grain", "horses", "timber", "spices", "lumber")


@pytest.fixture
def seeded(test_args, test_pool):
    market_seed.create_market(test_args, config=None)
    yield


def test_the_market_is_an_unowned_shop_on_the_barbarian_account(seeded, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select bankaccount, ownermoniker from shop.__shop where moniker = %s", (MARKET,))
            row = cur.fetchone()
    assert row["bankaccount"] == "barbarians_bank"
    assert row["ownermoniker"] is None


def test_each_market_item_has_its_shop_price_and_buy_back_from_resources(seeded, test_args, test_pool):
    from empyre import player
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select moniker, price, buyprice from shop.__shop_item where moniker = any(%s)", (list(ITEMS),))
            rows = {r["moniker"]: r for r in cur.fetchall()}
    for name in ITEMS:
        assert rows[name]["price"] == player.RESOURCES[name]["price"], name
        assert rows[name]["buyprice"] == player.RESOURCES[name]["buyprice"], name


def test_the_market_writes_no_hotkey():
    """Keys are not stored on shared items. The market seed writes price and buyprice only."""
    from pathlib import Path
    src = Path(market_seed.__file__).read_text(encoding="utf-8")
    assert "hotkey" not in src.lower()


def test_the_stock_matches_the_seed(seeded, approved_market_stock, test_args, test_pool):
    expected = {"grain": 20000, "horses": 100, "timber": 1000, "spices": 0, "lumber": 0}
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select itemmoniker, count from shop.__shop_storage where shopmoniker = %s", (MARKET,))
            got = {r["itemmoniker"]: r["count"] for r in cur.fetchall()}
    assert got == expected


def test_a_rerun_changes_nothing(seeded, test_args, test_pool):
    market_seed.create_market(test_args, config=None)
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from shop.__shop_storage where shopmoniker = %s", (MARKET,))
            assert cur.fetchone()["n"] == len(ITEMS)
            cur.execute("select count(*) as n from shop.__shop where moniker = %s", (MARKET,))
            assert cur.fetchone()["n"] == 1


def test_land_is_not_a_shop_item(seeded, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count(*) as n from shop.__shop_item where moniker = 'land'")
            assert cur.fetchone()["n"] == 0


def test_the_market_account_comes_from_trade_config(tmp_path, monkeypatch):
    import json
    from empyre import trade_config

    cfg = tmp_path / "zoid6.json"
    cfg.write_text(json.dumps({"trade": {"counterparty": "market_bank_alt"}}), encoding="utf-8")
    monkeypatch.setattr(trade_config, "_zoid6_path", lambda: str(cfg))
    assert market_seed.bank_account() == "market_bank_alt"
