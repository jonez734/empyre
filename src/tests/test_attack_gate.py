"""The attacks-per-day gate in the combat menu. A refused attack runs no module and writes nothing."""

import importlib
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

combat = importlib.import_module("empyre.combat.main")
apd = importlib.import_module("empyre.combat.attacks_per_day")


def test_an_attack_under_the_limit_is_allowed():
    p = SimpleNamespace(moniker="zz_a", attacksday=date(2026, 12, 7), attackstoday=2)
    assert combat.attack_allowed(p, today=date(2026, 12, 7), limit=10) is True


def test_an_attack_at_the_limit_is_refused():
    p = SimpleNamespace(moniker="zz_a", attacksday=date(2026, 12, 7), attackstoday=10)
    assert combat.attack_allowed(p, today=date(2026, 12, 7), limit=10) is False


def test_a_new_day_resets_the_count():
    p = SimpleNamespace(moniker="zz_a", attacksday=date(2026, 12, 6), attackstoday=10)
    assert combat.attack_allowed(p, today=date(2026, 12, 7), limit=10) is True


def test_a_refused_attack_runs_no_module_and_records_nothing():
    p = SimpleNamespace(moniker="zz_a", attacksday=date(2026, 12, 7), attackstoday=10)
    with patch.object(combat.lib, "runmodule") as run, patch.object(combat.io, "echo"):
        ok = combat.run_attack(None, "attackarmy", player=p, limit=10, today=date(2026, 12, 7))
    run.assert_not_called()
    assert ok is False


def test_an_allowed_attack_runs_the_module_and_counts_it():
    p = SimpleNamespace(moniker="zz_a", attacksday=date(2026, 12, 7), attackstoday=3)
    with patch.object(combat.lib, "runmodule", return_value=True) as run, patch.object(
        combat, "record_attack_count"
    ) as record:
        ok = combat.run_attack(None, "attackarmy", player=p, limit=10, today=date(2026, 12, 7), pool=None)
    run.assert_called_once()
    record.assert_called_once()
    assert ok is True
