"""EmpyreBankService: empyre's exchange of its coins against the bank's tokens.

Empyre supplies its own coin-to-token rate (``player.EXCHANGE_RATIO``) and passes it to bbsengine6's
``BankService.exchange``. It refuses non-positive amounts before they reach the ledger.
"""

from __future__ import annotations

import argparse
from typing import Any, Dict

from bbsengine6 import bank as bbs_bank

from empyre import player as empyre_player


class EmpyreBankService:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self._bank = bbs_bank.BankService(args)

    def exchange(self, moniker: str, amount: int, *, to: str, token_moniker: str) -> Dict[str, Any]:
        """Convert ``amount`` between the bank's credits and tokens at empyre's rate (``to`` is ``"tokens"`` or ``"credits"``)."""
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            return {"success": False, "message": "Amount must be a positive whole number"}
        return self._bank.exchange(
            moniker,
            amount,
            to=to,
            ratio=empyre_player.EXCHANGE_RATIO,
            token_moniker=token_moniker,
        )
