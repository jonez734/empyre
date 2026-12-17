"""The market is restocked by a sysop only, through the shared restock. Nothing else writes its stock."""

import pytest
from bbsengine6 import database
from bbsengine6.shop import restock

from empyre.market import seed as market_seed


@pytest.fixture
def market(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select balance from bank.__account where moniker = 'barbarians_bank'")
            original_balance = int(cur.fetchone()["balance"])
            cur.execute("update bank.__account set balance = greatest(balance, 10000) where moniker = 'barbarians_bank'")
        c.commit()
    market_seed.create_market(test_args, config=None)
    yield
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("update bank.__account set balance = %s where moniker = 'barbarians_bank'",
                        (original_balance,))
        c.commit()


def test_a_sysop_restocks_the_market(market, approved_market_stock, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = restock.add(c, "market", "horses", 5, sysop=True)
        c.commit()
    assert result["success"] is True
    assert result["count"] == 105


def test_a_non_sysop_is_refused_and_nothing_changes(market, approved_market_stock, test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        result = restock.add(c, "market", "horses", 5, sysop=False)
        c.rollback()
    assert result["success"] is False
    with database.connect(test_args, pool=test_pool) as c:
        with database.cursor(c) as cur:
            cur.execute("select count from shop.__shop_storage where shopmoniker='market' and itemmoniker='horses'")
            assert cur.fetchone()["count"] == 100


def test_nothing_in_the_code_refills_the_market_on_its_own():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "empyre"
    offenders = []
    for f in root.rglob("*.py"):
        text = f.read_text(encoding="utf-8")
        if "shop.__shop_storage" in text and "'market'" in text and f.name not in ("seed.py",):
            offenders.append(f.name)
    assert not offenders, offenders
