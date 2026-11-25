"""EmpyreBankService.exchange: empyre supplies its own rate and refuses non-positive amounts.

The rate is a named constant in empyre.player (EXCHANGE_RATIO). The wrapper passes it to bbsengine6's BankService.exchange
and never lets a caller send a non-positive amount through.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from empyre import player as empyre_player
from empyre.services.bank import EmpyreBankService


def test_the_exchange_rate_is_a_named_positive_integer_pair():
    num, den = empyre_player.EXCHANGE_RATIO
    assert isinstance(num, int) and isinstance(den, int)
    assert num > 0 and den > 0


def test_the_agreed_rate_is_two_tokens_per_coin():
    # Pinned to the agreed value, so changing the rate is a deliberate, reviewed change.
    assert empyre_player.EXCHANGE_RATIO == (2, 1)


def test_exchange_passes_empyres_rate_to_bbsengine6():
    fake = MagicMock(return_value={"success": True, "tokens": 6})
    with patch("empyre.services.bank.bbs_bank.BankService") as cls:
        cls.return_value.exchange = fake
        svc = EmpyreBankService(SimpleNamespace(debug=False))
        svc.exchange("jam", 4, to="tokens", token_moniker="jam_tokens")
    fake.assert_called_once()
    assert fake.call_args.kwargs["ratio"] == empyre_player.EXCHANGE_RATIO
    assert fake.call_args.kwargs["to"] == "tokens"


@pytest.mark.parametrize("amount", [0, -1])
def test_a_non_positive_amount_is_refused_before_reaching_the_ledger(amount):
    with patch("empyre.services.bank.bbs_bank.BankService") as cls:
        svc = EmpyreBankService(SimpleNamespace(debug=False))
        result = svc.exchange("jam", amount, to="tokens", token_moniker="jam_tokens")
    assert result["success"] is False
    cls.return_value.exchange.assert_not_called()
