"""empyre/shop/owner.py assigns and clears the owner of any shop. Sysop only. The owner must be an empyre player (the
completer and the check) and an engine member (the shared foreign key). It names no shop."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

owner = importlib.import_module("empyre.shop.owner")
SRC = Path(owner.__file__).read_text(encoding="utf-8")


def _conn(player_row=("zz_p",)):
    cur = MagicMock()
    cur.fetchone.return_value = player_row
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn, cur


def test_the_module_names_no_shop():
    assert "ironworks" not in SRC
    assert "barbarians" not in SRC


def test_a_non_sysop_cannot_assign_and_nothing_is_written():
    conn, cur = _conn()
    result = owner.assign(conn, "market", "zz_p", sysop=False)
    assert result["success"] is False
    cur.execute.assert_not_called()


def test_an_unknown_player_is_refused_and_nothing_is_written():
    conn, cur = _conn(player_row=None)
    result = owner.assign(conn, "market", "zz_nobody", sysop=True)
    assert result["success"] is False
    assert not any("update" in c.args[0] for c in cur.execute.call_args_list)


def test_a_sysop_assigns_the_owner_of_the_named_shop():
    conn, cur = _conn()
    result = owner.assign(conn, "market", "zz_p", sysop=True)
    assert result["success"] is True
    update = [c for c in cur.execute.call_args_list if "update shop.__shop" in c.args[0]][0]
    assert update.args[1][0] == "zz_p"
    assert update.args[1][1] == "market"


def test_a_sysop_clears_the_owner_of_the_named_shop():
    conn, cur = _conn()
    result = owner.clear(conn, "market", sysop=True)
    assert result["success"] is True
    update = [c for c in cur.execute.call_args_list if "update shop.__shop" in c.args[0]][0]
    assert update.args[1] == ("market",)
    assert "ownermoniker = null" in update.args[0]


def test_a_non_sysop_cannot_clear():
    conn, cur = _conn()
    assert owner.clear(conn, "market", sysop=False)["success"] is False
    cur.execute.assert_not_called()
