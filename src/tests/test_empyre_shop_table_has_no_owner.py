"""empyre.__shop has no owner column: the owner lives in shop.__shop. A from-scratch install must not recreate the column."""

from pathlib import Path


def test_the_empyre_shop_table_definition_has_no_owner_column():
    text = (Path(__file__).resolve().parents[1] / "empyre" / "sql" / "__shop.sql").read_text(encoding="utf-8")
    assert "ownermoniker" not in text
    assert "empyre.__player" not in text
