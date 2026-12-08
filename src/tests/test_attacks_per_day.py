"""The attacks-per-day throttle (handbook/todo/attacks-per-day.md).

Pure rules: the day rollover, the count, and the limit read from config. The database writes are tested separately.
"""

import importlib
import json
from datetime import date, datetime

apd = importlib.import_module("empyre.combat.attacks_per_day")


def test_the_default_limit_is_ten(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({}), encoding="utf-8")
    assert apd.attacks_per_day_limit(str(p)) == 10


def test_the_limit_is_read_from_config(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {"attacks_per_day": 4}}), encoding="utf-8")
    assert apd.attacks_per_day_limit(str(p)) == 4


def test_a_missing_config_uses_the_default(tmp_path):
    assert apd.attacks_per_day_limit(str(tmp_path / "nope.json")) == 10


def test_a_negative_limit_is_treated_as_zero(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"combat": {"attacks_per_day": -3}}), encoding="utf-8")
    assert apd.attacks_per_day_limit(str(p)) == 0


def test_the_count_for_a_new_day_starts_at_zero():
    assert apd.attacks_today(stored_day=date(2026, 12, 6), stored_count=9, today=date(2026, 12, 7)) == 0


def test_the_count_for_the_same_day_is_kept():
    assert apd.attacks_today(stored_day=date(2026, 12, 7), stored_count=3, today=date(2026, 12, 7)) == 3


def test_no_stored_day_means_zero():
    assert apd.attacks_today(stored_day=None, stored_count=None, today=date(2026, 12, 7)) == 0


def test_an_attack_is_allowed_while_under_the_limit():
    assert apd.may_attack(count=9, limit=10) is True


def test_an_attack_is_refused_at_the_limit():
    assert apd.may_attack(count=10, limit=10) is False


def test_zero_limit_refuses_every_attack():
    assert apd.may_attack(count=0, limit=0) is False


def test_recording_an_attack_on_a_new_day_sets_the_count_to_one():
    day, count = apd.record_attack(stored_day=date(2026, 12, 6), stored_count=9, today=date(2026, 12, 7))
    assert (day, count) == (date(2026, 12, 7), 1)


def test_recording_an_attack_on_the_same_day_adds_one():
    day, count = apd.record_attack(stored_day=date(2026, 12, 7), stored_count=3, today=date(2026, 12, 7))
    assert (day, count) == (date(2026, 12, 7), 4)


def test_the_day_is_taken_from_the_play_timestamp():
    assert apd.play_day(datetime(2026, 12, 7, 23, 30)) == date(2026, 12, 7)


def test_no_play_timestamp_means_no_day():
    assert apd.play_day(None) is None
