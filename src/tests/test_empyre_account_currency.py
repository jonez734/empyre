"""empyre --install sets empyre's accounts to coins: the shop and barbarian accounts, and the accounts of empyre players
who are not also casino players (a shared account stays credits until its owner splits it)."""

import importlib
from unittest.mock import MagicMock

bank_install = importlib.import_module("empyre.bank_install")


def _conn(players, casino_players=()):
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchone.return_value = (True,)
    cur.fetchall.side_effect = [
        [{"membermoniker": p} for p in players],
        [{"membermoniker": p} for p in casino_players],
        [{"bankaccount": "sawmill_mainland_1"}, {"bankaccount": "market_bank"}],
    ]
    return conn, cur


def _accounts_to_update(conn, cur):
    from unittest.mock import patch

    with patch("bbsengine6.bank.account.set_currency_guarded",
               return_value={"success": True, "changed": 0}) as update:
        bank_install.set_empyre_currency(conn)
    return update.call_args.args[2]


def test_the_empyre_bank_accounts_are_set_to_coins():
    conn, cur = _conn([])
    accounts = _accounts_to_update(conn, cur)
    for name in ("empyre_bank", "ironworks_bank", "barbarians_bank"):
        assert name in accounts, name
    assert "sawmill_mainland_1" in accounts


def test_an_empyre_player_who_is_not_a_casino_player_gets_coins():
    conn, cur = _conn(["alice"], casino_players=[])
    accounts = _accounts_to_update(conn, cur)
    assert "alice" in accounts


def test_a_shared_empyre_and_casino_account_is_left_alone():
    conn, cur = _conn(["jam"], casino_players=["jam"])
    accounts = _accounts_to_update(conn, cur)
    assert "jam" not in accounts


def test_the_currency_step_reads_tuple_rows_from_a_plain_cursor():
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    cur.fetchone.return_value = (False,)
    cur.fetchall.side_effect = [[("alice",)], [("sawmill_mainland_1",)]]
    accounts = _accounts_to_update(conn, cur)
    assert "alice" in accounts
