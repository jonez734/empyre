"""The empyre shop schema references shop.__shop and keeps only the town's own columns. Static checks: the SQL files
are read as text, so these run without a database. The live migration is verified against a database, not here.
"""

import re
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql"


def _text(name: str) -> str:
    return (SQL / name).read_text(encoding="utf-8")


def _strip_comments(sql: str) -> str:
    return "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))


def test_the_town_row_references_the_shared_shop_record():
    sql = _strip_comments(_text("__shop.sql"))
    assert re.search(r"references\s+shop\.__shop\(moniker\)", sql), "empyre.__shop must reference shop.__shop"
    assert re.search(r"references\s+empyre\.__building\(moniker\)", sql), "every Empyre Shop must be a Building"
    assert "on delete cascade" in sql


def test_the_town_row_keeps_no_shop_record_columns():
    """status, modulepath and dateupdated live in shop.__shop; empyre.__shop must not repeat them."""
    sql = _strip_comments(_text("__shop.sql"))
    for column in ("status", "modulepath", "dateupdated"):
        assert f'"{column}"' not in sql, f"empyre.__shop must not carry {column}"


def test_the_town_row_keeps_its_own_location_and_datecreated():
    sql = _strip_comments(_text("__shop.sql"))
    assert '"location"' in sql
    assert '"datecreated"' in sql


def test_the_view_selects_no_owner_column_from_the_town_row():
    """The stale s.owner column no longer exists on empyre.__shop; the owner is ownermoniker on shop.__shop."""
    sql = _strip_comments(_text("shop.sql"))
    assert "s.owner," not in sql and "s.owner\n" not in sql
    assert "ownermoniker" in sql


def test_the_view_reads_the_shared_fields_from_shop_and_the_location_from_empyre():
    sql = _strip_comments(_text("shop.sql"))
    assert "from shop.__shop" in sql
    assert "join empyre.__shop" in sql
    assert "t.location" in sql
    assert "join empyre.__building" in sql
    assert "b.location as building_location" in sql


def test_the_migration_refuses_orphans_before_it_changes_anything():
    """The FK fails on an orphan, so the migration must check first and stop with a message."""
    sql = _text("migrate_shop_town_references_shop.sql")
    refuse = sql.index("raise exception")
    add_fk = sql.index("add constraint fk_empyre_shop_shop")
    assert refuse < add_fk


def test_the_migration_is_idempotent_for_the_fk_and_the_columns():
    sql = _text("migrate_shop_town_references_shop.sql")
    assert "pg_constraint where conname = 'fk_empyre_shop_shop'" in sql
    assert "drop column if exists status" in sql
    assert "drop column if exists modulepath" in sql
    assert "drop column if exists dateupdated" in sql


def test_shop_building_migration_backfills_before_adding_the_fk():
    sql = _text("migrate_shop_buildings.sql")
    assert sql.index("insert into empyre.__building") < sql.index("add constraint fk_empyre_shop_building")
    assert "on conflict (moniker) do nothing" in sql
    assert "bankaccount is distinct from" in sql
    assert "ownermoniker is distinct from" in sql
