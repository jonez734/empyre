"""The market shop is seeded from player.RESOURCES (prices) and empyre.json (stock). Owner null, account barbarians_bank.

Hotkeys are unique across all shops. Cannons hold 1 and cannonballs 0; the market's items take unused hex digits.
Runs against zoid6test; every row it writes is removed afterwards.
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
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("delete from shop.__shop_storage where shopmoniker = %s", (MARKET,))
            cur.execute("delete from shop.__shop where moniker = %s", (MARKET,))
            cur.execute("delete from shop.__shop_item where moniker = any(%s)", (list(ITEMS),))
        c.commit()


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


def test_hotkeys_are_unique_across_all_shops(seeded, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select hotkey from shop.__shop_item where hotkey is not null")
            keys = [r["hotkey"] for r in cur.fetchall()]
    assert len(keys) == len(set(keys)), keys


def test_the_stock_matches_the_seed(seeded, test_args, test_pool):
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
