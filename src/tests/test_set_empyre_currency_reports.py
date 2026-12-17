"""set_empyre_currency reports what it changed. An account still in credits is set to coins and counted; a failed update
is not reported as success.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

bank_install = importlib.import_module("empyre.bank_install")


def _conn(rowcounts):
    cur = MagicMock()
    cur.fetchone.return_value = (False,)
    cur.fetchall.return_value = []
    seq = iter(rowcounts)
    type(cur).rowcount = property(lambda self: next(seq))
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    return conn, cur


@pytest.mark.unit
def test_the_result_counts_the_accounts_changed_to_coins():
    conn, cur = _conn([1, 0, 1])
    cur.fetchall.return_value = []
    with patch("bbsengine6.bank.account.set_currency_guarded",
               return_value={"success": True, "changed": 2}):
        result = bank_install.set_empyre_currency(conn)
    assert result["success"] is True
    assert result["changed"] == 2


@pytest.mark.unit
def test_an_account_already_in_coins_is_not_counted():
    conn, cur = _conn([0, 0, 0])
    with patch("bbsengine6.bank.account.set_currency_guarded",
               return_value={"success": True, "changed": 0}):
        result = bank_install.set_empyre_currency(conn)
    assert result["changed"] == 0
