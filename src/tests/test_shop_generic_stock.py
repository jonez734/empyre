"""empyre/shop/stock.py reads and changes stock for any shop by moniker. It names no shop."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

stock = importlib.import_module("empyre.shop.stock")
SRC = Path(stock.__file__).read_text(encoding="utf-8")


def _conn(row):
    cur = MagicMock()
    cur.fetchone.return_value = row
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn, cur


def test_the_module_names_no_shop():
    assert "ironworks" not in SRC
    assert "barbarians" not in SRC


def test_count_is_read_for_the_named_shop_and_item():
    conn, cur = _conn({"count": 7})
    assert stock.count(conn, "market", "grain") == 7
    assert cur.execute.call_args.args[1] == ("market", "grain")


def test_count_accepts_a_tuple_row():
    conn, _ = _conn((7,))
    assert stock.count(conn, "market", "grain") == 7


def test_a_missing_stock_row_reads_as_none():
    conn, _ = _conn(None)
    assert stock.count(conn, "market", "grain") is None


def test_stock_can_cover_is_a_pure_check():
    assert stock.can_cover(stock_count=5, count=5) is True
    assert stock.can_cover(stock_count=4, count=5) is False
