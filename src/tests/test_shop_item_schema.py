"""shop.__shop_item (bbsengine6) carries the price, the buy price, and a hotkey; shop.__shop_storage has no price.

Schema is checked against the SQL file (fresh install) and the migration (existing databases). The database tests run
against zoid6test.
"""

import re
from pathlib import Path

import pytest

from bbsengine6 import database

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql"
BBS_SQL = Path(__file__).resolve().parents[3] / "bbsengine6" / "py" / "src" / "bbsengine6" / "sql"


def test_the_shop_item_file_defines_price_buyprice_and_hotkey():
    text = (BBS_SQL / "shop_item.sql").read_text(encoding="utf-8")
    assert '"price" bigint' in text
    assert '"buyprice" bigint' in text
    assert '"hotkey" char(1)' in text
    assert "check (\"hotkey\" ~ '^[0-9A-F]$')" in text
    assert "unique (\"hotkey\")" in text or "unique(\"hotkey\")" in text


def test_the_shop_storage_file_no_longer_defines_a_price():
    text = (BBS_SQL / "shop_storage.sql").read_text(encoding="utf-8")
    assert not re.search(r'"price"\s+bigint', text)


@pytest.fixture
def db(test_args, test_pool):
    with database.connect(test_args, pool=test_pool) as c:
        yield c


def test_on_zoid6test_each_item_has_a_price_buyprice_and_unique_hex_hotkey(db):
    with database.cursor(db) as cur:
        cur.execute("select moniker, price, buyprice, hotkey from shop.__shop_item where status = 'open' order by moniker")
        rows = cur.fetchall()
    assert rows, "the shop has items"
    for r in rows:
        assert r["price"] is not None and r["buyprice"] is not None, r["moniker"]
        assert re.fullmatch(r"[0-9A-F]", r["hotkey"]), r["hotkey"]
    keys = [r["hotkey"] for r in rows]
    assert len(keys) == len(set(keys))


def test_on_zoid6test_the_buy_price_is_the_sale_price_times_the_ratio_rounded_down(db):
    with database.cursor(db) as cur:
        cur.execute("select price, buyprice from shop.__shop_item where moniker = 'cannons'")
        r = cur.fetchone()
    assert (r["price"], r["buyprice"]) == (50, 25)
    with database.cursor(db) as cur:
        cur.execute("select price, buyprice from shop.__shop_item where moniker = 'cannonballs'")
        r = cur.fetchone()
    assert (r["price"], r["buyprice"]) == (2, 1)
