"""empyre --install sets empyre's accounts to coins: the shop and barbarian accounts, and the accounts of empyre players
who are not also casino players (a shared account stays credits until its owner splits it)."""

import importlib
from unittest.mock import MagicMock

bank_install = importlib.import_module("empyre.bank_install")


def _conn(players, casino_players=()):
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchall.side_effect = [
        [{"membermoniker": p} for p in players],
        [{"membermoniker": p} for p in casino_players],
    ]
    return conn, cur


def test_the_empyre_bank_accounts_are_set_to_coins():
    conn, cur = _conn([])
    bank_install.set_empyre_currency(conn)
    sqls = " ".join(c.args[0] for c in cur.execute.call_args_list)
    assert "currency" in sqls and "coins" in sqls
    params = [c.args[1] for c in cur.execute.call_args_list if len(c.args) > 1]
    flat = [v for p in params for v in (p if isinstance(p, (list, tuple)) else [p])]
    for name in ("empyre_bank", "ironworks_bank", "barbarians_bank"):
        assert name in flat, name


def test_an_empyre_player_who_is_not_a_casino_player_gets_coins():
    conn, cur = _conn(["alice"], casino_players=[])
    bank_install.set_empyre_currency(conn)
    flat = [v for c in cur.execute.call_args_list if len(c.args) > 1 for v in
            (c.args[1] if isinstance(c.args[1], (list, tuple)) else [c.args[1]])]
    assert "alice" in flat


def test_a_shared_empyre_and_casino_account_is_left_alone():
    conn, cur = _conn(["jam"], casino_players=["jam"])
    bank_install.set_empyre_currency(conn)
    flat = [v for c in cur.execute.call_args_list if len(c.args) > 1 for v in
            (c.args[1] if isinstance(c.args[1], (list, tuple)) else [c.args[1]])]
    assert "jam" not in flat


def test_the_currency_step_reads_tuple_rows_from_a_plain_cursor():
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchall.side_effect = [[("alice",)], []]
    bank_install.set_empyre_currency(conn)
    flat = [v for c in cur.execute.call_args_list if len(c.args) > 1 for v in
            (c.args[1] if isinstance(c.args[1], (list, tuple)) else [c.args[1]])]
    assert "alice" in flat
