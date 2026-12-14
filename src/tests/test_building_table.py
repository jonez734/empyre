"""empyre.__building: one row per building, with its own bank account and an optional owner (handbook/todo/sawmill.md, step 3).

The SQL is pinned against the file, so a fresh install and the live database agree. The owner is nullable and is an engine
member, not an empyre player. The account is a bank account, so the building can run unowned.
"""

import re
from pathlib import Path

import pytest

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql"


def _text(name):
    return (SQL / name).read_text(encoding="utf-8")


@pytest.mark.unit
def test_the_building_table_is_keyed_by_moniker_and_has_a_kind_and_location():
    text = _text("__building.sql")
    assert "create table if not exists empyre.__building" in text
    assert re.search(r'"moniker"\s+citext not null primary key', text)
    assert '"kind"' in text
    assert '"location"' in text


@pytest.mark.unit
def test_the_building_account_references_the_bank_account():
    flat = " ".join(_text("__building.sql").split())
    assert "bankaccount" in flat
    assert "references bank.__account(moniker)" in flat


@pytest.mark.unit
def test_the_owner_is_nullable_and_references_the_engine_member_not_the_player():
    flat = " ".join(_text("__building.sql").split())
    owner = [part for part in flat.split(",") if "ownermoniker" in part][0]
    assert "not null" not in owner
    assert "references engine.__member(moniker)" in flat
    assert "empyre.__player" not in flat


@pytest.mark.unit
def test_the_building_view_adds_the_viewers_local_time():
    text = _text("building.sql")
    assert "empyre.building" in text
    assert "from empyre.__building" in text
    assert "dateupdatedlocal" in text


@pytest.mark.unit
def test_startup_creates_the_building_table_and_view_in_order():
    startup = __import__("importlib").import_module("empyre.startup.main")
    names = [c for c, _ in startup.CLASSES]
    assert names.index("empyre.__building") < names.index("empyre.building")
