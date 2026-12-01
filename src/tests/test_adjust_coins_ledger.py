"""Turn adjustments change player.coins in memory (the monks' donation, the overdraft clamp). They must be booked to
the bank ledger, or the next load (sync_player_coins, which reads the bank) silently undoes them.

This test pins the current gap: the adjustment is not written to the bank. It is an expected failure until the
owner decides how these are booked.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre import player as libplayer


def _player(coins):
    p = libplayer.Player.__new__(libplayer.Player)
    p.args = argparse.Namespace(debug=False, databasename="zoid6test")
    p.moniker = "tester"
    p.coins = coins
    return p


@pytest.mark.xfail(strict=True, reason="monk donation and overdraft clamp change coins without a bank entry; "
                   "owner to decide how these are booked (see handbook/todo/coins-migration-finding.md)")
def test_a_donation_to_the_monks_is_booked_to_the_bank():
    p = _player(libplayer.MAXCOINS + 1000)
    bank = MagicMock()
    bank.get_balance.return_value = libplayer.MAXCOINS + 1000
    with patch.object(libplayer.bank, "BankService", return_value=bank, create=True):
        p._apply_coin_rules() if hasattr(p, "_apply_coin_rules") else None
    bank.add_funds.assert_called() or bank.remove_funds.assert_called()
