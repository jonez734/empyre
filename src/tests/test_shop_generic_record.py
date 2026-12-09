"""empyre/shop/record.py reads any shop's record from the shared shop.__shop table by moniker. It names no shop."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

record = importlib.import_module("empyre.shop.record")
SRC = Path(record.__file__).read_text(encoding="utf-8")


def test_the_module_names_no_shop():
    assert "ironworks" not in SRC
    assert "barbarians" not in SRC


def test_bank_account_is_read_for_the_named_shop():
    cur = MagicMock()
    cur.fetchone.return_value = {"moniker": "market", "bankaccount": "barbarians_bank", "ownermoniker": None}
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert record.bank_account(conn, "market") == "barbarians_bank"
    assert cur.execute.call_args.args[1] == ("market",)


def test_an_unknown_shop_has_no_bank_account():
    cur = MagicMock()
    cur.fetchone.return_value = None
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert record.bank_account(conn, "nope") is None


def test_owner_is_read_for_the_named_shop():
    cur = MagicMock()
    cur.fetchone.return_value = {"ownermoniker": "zz_owner"}
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert record.owner(conn, "ironworks") == "zz_owner"


def test_the_reader_accepts_a_tuple_row_cursor():
    cur = MagicMock()
    cur.fetchone.return_value = ("barbarians_bank",)
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert record.bank_account(conn, "market") == "barbarians_bank"


def test_the_owner_reader_accepts_a_tuple_row_cursor():
    cur = MagicMock()
    cur.fetchone.return_value = ("zz_owner",)
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    assert record.owner(conn, "ironworks") == "zz_owner"
