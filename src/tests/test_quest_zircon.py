"""Zircon follows archive/empire6/mdl.emp.delx3.txt:50580-50805.

A gift roll wins 9 in 20. A loss rolls for enrage (2 in 15): enraged takes the losses, otherwise Zircon "can't see you
now" and nothing is taken.
"""

import importlib
from unittest.mock import MagicMock, patch

import pytest

zircon = importlib.import_module("empyre.quests.zircon.main")


def _player(**overrides):
    p = MagicMock(moniker="tester", land=5000, coins=20000, nobles=10, serfs=2000, turncount=10)
    p.getresource.return_value = {"singular": "x", "plural": "xs", "emoji": ""}
    for k, v in overrides.items():
        setattr(p, k, v)
    return p


def test_the_enrage_roll_is_two_in_fifteen():
    assert zircon.RAGE_AT_OR_BELOW == 4
    assert zircon.RAGE_DICE == [(30, 1)]


def test_the_gift_roll_is_nine_in_twenty():
    assert zircon.WIN_AT_OR_BELOW == 18
    assert zircon.WIN_DICE == [(40, 1)]


def test_a_lost_gift_roll_that_does_not_enrage_takes_nothing(test_args):
    player = _player()
    with patch.object(zircon.roll, "attempt", return_value=False), \
         patch.object(zircon.roll, "roll_total", return_value=30), \
         patch.object(zircon.io, "echo") as echo, \
         patch.object(zircon.lib, "newsentry"):
        assert zircon.main(test_args, player=player) is False
    assert player.land == 5000
    assert player.nobles == 10
    assert player.serfs == 2000
    assert any("can't see you now" in str(c) for c in echo.call_args_list)


def _ledger(balance):
    """A bank stand-in that tracks one balance, so the gold loss can be read back."""
    state = {"balance": balance}
    bank = MagicMock()
    bank.get_balance.side_effect = lambda moniker: state["balance"]

    def remove(moniker, amount, **kw):
        state["balance"] -= amount
        return {"success": True}

    def add(moniker, amount, **kw):
        state["balance"] += amount
        return {"success": True}

    bank.remove_funds.side_effect = remove
    bank.add_funds.side_effect = add
    return bank, state


def test_an_enraged_zircon_takes_the_archive_losses(test_args):
    player = _player(land=5000, nobles=10, serfs=2000)
    bank, state = _ledger(20000)
    with patch.object(zircon.roll, "attempt", return_value=False), \
         patch.object(zircon.roll, "roll_total", return_value=1), \
         patch.object(zircon.bank, "BankService", return_value=bank), \
         patch.object(zircon.io, "echo"), \
         patch.object(zircon.lib, "newsentry"):
        assert zircon.main(test_args, player=player) is False
    # delx3.txt:50796-50799: acres -2000, gold -9000, nobles -4, serfs -600.
    assert player.land == 3000
    assert player.nobles == 6
    assert player.serfs == 1400
    assert state["balance"] == 11000
    assert player.coins == 11000


def test_the_archive_floors_apply_to_enraged_losses(test_args):
    # A player with little land is floored to 100 acres, as the archive does at delx3.txt:50796.
    player = _player(land=2500, nobles=3, serfs=700)
    bank, state = _ledger(5000)
    with patch.object(zircon.roll, "attempt", return_value=False), \
         patch.object(zircon.roll, "roll_total", return_value=1), \
         patch.object(zircon.bank, "BankService", return_value=bank), \
         patch.object(zircon.io, "echo"), \
         patch.object(zircon.lib, "newsentry"):
        zircon.main(test_args, player=player)
    assert player.land == 100
    assert player.nobles == 1
    assert player.serfs == 100
    # Gold under 9001 after the -9000 is set to 1000 (archive x(3) floor), so the balance ends at 1000.
    assert state["balance"] == 1000


def test_a_won_gift_roll_pays_out_and_records_the_news(test_args):
    player = _player()
    bank = MagicMock()
    bank.get_balance.return_value = 20000
    with patch.object(zircon.roll, "attempt", return_value=True), \
         patch.object(zircon.bank, "BankService", return_value=bank), \
         patch.object(zircon, "die", return_value=1), \
         patch.object(zircon.roll, "roll_total", return_value=99), \
         patch.object(zircon.io, "echo"), \
         patch.object(zircon.lib, "newsentry") as news:
        assert zircon.main(test_args, player=player) is True
    news.assert_called_once()
    # Tier 1 face 1 is 8000 acres.
    assert player.land == 5000 + 8000


def test_turns_gift_returns_two_turns_and_is_floored_at_zero():
    player = _player(turncount=1)
    gifts = []
    zircon._give(player, MagicMock(), "turns", 2, gifts)
    assert player.turncount == 0
    player2 = _player(turncount=10)
    zircon._give(player2, MagicMock(), "turns", 2, [])
    assert player2.turncount == 8


def test_the_extra_gifts_are_the_archive_set():
    assert [(d, a, r, n) for (d, a), (_, _, r, n) in zip(
        [(e[0], e[1]) for e in zircon.EXTRA_GIFTS], zircon.EXTRA_GIFTS
    )] == [
        ([(20, 1)], 3, "turns", 2),
        ([(20, 1)], 3, "exports", 10),
        ([(50, 1)], 3, "dragons", 1),
    ]


@pytest.mark.parametrize("tier", [zircon.TIER1, zircon.TIER2, zircon.TIER3])
def test_each_tier_has_five_faces(tier):
    assert len(tier) == 5
