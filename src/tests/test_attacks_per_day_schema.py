"""The attacks-per-day columns exist on empyre.__player, both in the fresh create and in the migration."""

from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql"


def test_fresh_create_has_the_attack_columns():
    text = (SQL / "__player.sql").read_text(encoding="utf-8")
    assert '"attacksday" date' in text
    assert '"attackstoday" bigint' in text


def test_migration_adds_the_columns_idempotently():
    text = (SQL / "migrate_attacks_per_day.sql").read_text(encoding="utf-8")
    assert "add column if not exists attacksday date" in text
    assert "add column if not exists attackstoday bigint" in text


def test_the_player_attributes_include_the_attack_fields():
    import importlib

    player = importlib.import_module("empyre.player")
    assert "attacksday" in player.ATTRIBUTES
    assert "attackstoday" in player.ATTRIBUTES
