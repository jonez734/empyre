"""Quest rewards: reward.grant validates input, saves before echoing, and reverses a coin credit that cannot be saved.

Archive: raidpiratecamp grants 30,000 gold (archive/empire6/win1.txt:20).
"""

import importlib
from unittest.mock import patch

import pytest

reward = importlib.import_module("empyre.quests.reward")
raidpiratecamp = importlib.import_module("empyre.quests.raidpiratecamp.main")


class FakePlayer:
    """Just enough of Player for grant(): attributes, getresource, adjust, save."""

    def __init__(self, coins=1000, grain=50, moniker="tester", save_ok: object = True):
        self.moniker = moniker
        self.coins = coins
        self.grain = grain  # may be set to None by a test
        self._save_ok = save_ok  # True, False, or an Exception to raise from save()
        self.saved_values = None
        self.adjusted = 0

    def getresource(self, name, **kwargs):
        known = {"coins": {"singular": "gold", "plural": "gold"}, "grain": {"singular": "bushel", "plural": "bushels"}}
        if name not in known:
            return None
        return dict(known[name])

    def adjust(self):
        self.adjusted += 1

    def save(self, *a, **k):
        if isinstance(self._save_ok, Exception):
            raise self._save_ok
        if not self._save_ok:
            return None
        self.saved_values = (self.coins, self.grain)
        return True


class FakeBank:
    """A ledger with one balance. add/remove return the same dict shape as bbsengine6.bank."""

    def __init__(self, balance=1000, add_ok=True, remove_ok=True):
        self.balance = balance
        self.add_ok = add_ok
        self.remove_ok = remove_ok
        self.calls = []

    def add_funds(self, moniker, amount, **kw):
        self.calls.append(("add", amount, kw.get("transaction_type")))
        if not self.add_ok:
            return {"success": False, "message": "bank says no"}
        self.balance += amount
        return {"success": True}

    def remove_funds(self, moniker, amount, **kw):
        self.calls.append(("remove", amount, kw.get("transaction_type")))
        if not self.remove_ok:
            return {"success": False, "message": "Insufficient funds"}
        self.balance -= amount
        return {"success": True}

    def get_balance(self, moniker):
        return self.balance


@pytest.fixture
def echo():
    with patch.object(reward.io, "echo") as e:
        yield e


@pytest.fixture
def ledger():
    """Route bank.BankService to one FakeBank for the duration of a test."""
    bank = FakeBank()
    with patch.object(reward.bank, "BankService", return_value=bank):
        yield bank


# --- input validation: nothing changes, error is echoed at error level ---


@pytest.mark.parametrize("amount", [0, -5, True, 2.5, "30"])
def test_bad_amount_raises_and_changes_nothing(test_args, echo, ledger, amount):
    player = FakePlayer()
    with pytest.raises(ValueError):
        reward.grant(test_args, player, "grain", amount, "test")
    assert player.grain == 50
    assert player.saved_values is None
    assert ledger.calls == []
    assert any(c.kwargs.get("level") == "error" for c in echo.call_args_list)


def test_unknown_resource_raises_and_changes_nothing(test_args, echo, ledger):
    player = FakePlayer()
    with pytest.raises(ValueError, match="not a known player resource"):
        reward.grant(test_args, player, "unobtainium", 5, "test")
    assert player.saved_values is None
    assert ledger.calls == []


def test_none_attribute_raises_before_changing(test_args, echo, ledger):
    player = FakePlayer()
    player.grain = None  # type: ignore[assignment]
    with pytest.raises(ValueError, match="is unset"):
        reward.grant(test_args, player, "grain", 5, "test")
    assert player.grain is None
    assert player.saved_values is None


# --- successful grants: saved, then echoed ---


def test_attribute_grant_saves_then_echoes(test_args, echo):
    player = FakePlayer(grain=50)
    assert reward.grant(test_args, player, "grain", 15, "test") is True
    assert player.grain == 65
    assert player.saved_values == (1000, 65)
    gain_lines = [c for c in echo.call_args_list if "You gain" in str(c)]
    assert len(gain_lines) == 1


def test_coin_grant_credits_bank_and_mirrors_balance(test_args, echo, ledger):
    player = FakePlayer(coins=1000)
    assert reward.grant(test_args, player, "coins", 30000, "test") is True
    assert ledger.calls == [("add", 30000, "quest_reward")]
    assert player.coins == 31000
    assert player.saved_values == (31000, 50)


# --- save failure: nothing is echoed as a gain, and coin credits are reversed ---


def test_save_failure_after_coin_credit_reverses_it_and_does_not_echo_gain(test_args, echo, ledger):
    player = FakePlayer(coins=1000, save_ok=RuntimeError("db down"))
    with pytest.raises(RuntimeError, match="db down"):
        reward.grant(test_args, player, "coins", 30000, "test")
    assert ledger.calls == [("add", 30000, "quest_reward"), ("remove", 30000, "quest_reward_reversed")]
    assert ledger.balance == 1000
    assert player.coins == 1000
    assert not any("You gain" in str(c) for c in echo.call_args_list)


def test_failed_reversal_logs_echoes_error_and_reraises(test_args, echo, ledger):
    ledger.remove_ok = False
    player = FakePlayer(coins=1000, save_ok=RuntimeError("db down"))
    with patch.object(reward, "logentry") as log:
        with pytest.raises(RuntimeError, match="db down"):
            reward.grant(test_args, player, "coins", 30000, "test")
    assert log.called
    assert any(
        c.kwargs.get("level") == "error" and "out of sync" in c.args[0] for c in echo.call_args_list
    )
    assert not any("You gain" in str(c) for c in echo.call_args_list)


def test_bank_refusal_raises_without_reversal(test_args, echo, ledger):
    ledger.add_ok = False
    player = FakePlayer(coins=1000)
    with pytest.raises(RuntimeError, match="bank refused"):
        reward.grant(test_args, player, "coins", 30000, "test")
    # The credit never happened, so there must be no reversal debit.
    assert ledger.calls == [("add", 30000, "quest_reward")]
    assert ledger.balance == 1000
    assert player.coins == 1000


def test_attribute_save_failure_restores_value(test_args, echo):
    player = FakePlayer(grain=50, save_ok=RuntimeError("db down"))
    with pytest.raises(RuntimeError):
        reward.grant(test_args, player, "grain", 15, "test")
    assert player.grain == 50


# --- pirate camp: archive amount ---


def test_pirate_camp_grants_archive_gold_on_win(test_args, echo, ledger):
    player = FakePlayer(coins=1000)
    with patch.object(raidpiratecamp.roll, "attempt", return_value=True):
        assert raidpiratecamp.main(test_args, player=player) is True
    assert raidpiratecamp.REWARD_COINS == 30000  # archive/empire6/win1.txt:20
    assert ledger.calls == [("add", 30000, "quest_reward")]


def test_pirate_camp_does_not_grant_on_loss(test_args, echo, ledger):
    player = FakePlayer(coins=1000)
    with patch.object(raidpiratecamp.roll, "attempt", return_value=False):
        assert raidpiratecamp.main(test_args, player=player) is False
    assert ledger.calls == []
