"""empyre/shop/restock.py adds stock to a named shop's item. Sysop only. It takes no coins. It names no shop."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

restock = importlib.import_module("empyre.shop.restock")
SRC = Path(restock.__file__).read_text(encoding="utf-8")


def _conn(row):
    cur = MagicMock()
    cur.fetchone.return_value = row
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn, cur


def test_the_module_names_no_shop():
    assert "ironworks" not in SRC
    assert "barbarians" not in SRC


def test_a_non_sysop_is_refused_and_nothing_is_written():
    conn, cur = _conn({"count": 3})
    result = restock.add(conn, "market", "grain", 5, sysop=False)
    assert result["success"] is False
    assert not any("update" in c.args[0] for c in cur.execute.call_args_list)


def test_a_sysop_adds_to_the_named_shops_item():
    conn, cur = _conn({"count": 3})
    result = restock.add(conn, "market", "grain", 5, sysop=True)
    assert result["success"] is True
    assert result["count"] == 8
    update = [c for c in cur.execute.call_args_list if "update empyre.__shop_storage" in c.args[0]][0]
    assert update.args[1] == (8, "market", "grain")


def test_a_count_below_one_is_refused():
    conn, cur = _conn({"count": 3})
    assert restock.add(conn, "market", "grain", 0, sysop=True)["success"] is False


def test_an_item_with_no_stock_row_is_refused():
    conn, _ = _conn(None)
    assert restock.add(conn, "market", "grain", 5, sysop=True)["success"] is False


def test_restock_takes_no_coins():
    conn, cur = _conn({"count": 3})
    restock.add(conn, "market", "grain", 5, sysop=True)
    assert not any("bank" in c.args[0] for c in cur.execute.call_args_list)
