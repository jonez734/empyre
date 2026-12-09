"""Every empyre SQL file that defines a table is split: __<name>.sql holds the table (and its grants), <name>.sql holds
only the view. Every view carries the player's timezone (currentmember.tz), as player.sql does. The install's class
list points each table and each view at its own file.
"""

import importlib
import re
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "empyre" / "sql"
startup = importlib.import_module("empyre.startup.main")

# Files that define a table and a view together, which must be split: each gets __<name>.sql and <name>.sql.
# The item and stock tables are bbsengine6's (shop schema), so they are not empyre's mixed files any more.
MIXED = ("island", "player", "fort", "colony", "newsentry", "mercs", "history", "ship", "shop")
# Table-only files: the Iron Works has no view, so it is only split into its table files (no view file).
TABLE_ONLY = ()


def text(name):
    return (SQL / name).read_text(encoding="utf-8")


def test_each_mixed_file_has_a_table_file_and_a_view_file():
    for name in MIXED:
        assert (SQL / f"__{name}.sql").exists(), f"missing __{name}.sql"
        assert (SQL / f"{name}.sql").exists(), f"missing {name}.sql"


def test_each_table_only_file_has_its_table_file():
    for name in TABLE_ONLY:
        assert (SQL / f"__{name}.sql").exists(), f"missing __{name}.sql"
        assert not (SQL / f"{name}.sql").exists(), f"{name}.sql should not exist: it has no view"


def test_the_table_file_holds_no_view():
    for name in MIXED:
        assert not re.search(r"create or replace view|create view", text(f"__{name}.sql"), re.I), f"__{name}.sql holds a view"


def test_the_view_file_holds_no_table():
    for name in MIXED:
        assert not re.search(r"create table", text(f"{name}.sql"), re.I), f"{name}.sql holds a table"


def test_every_view_has_the_players_timezone():
    for name in MIXED:
        body = text(f"{name}.sql")
        if re.search(r"create or replace view|create view", body, re.I):
            assert "timezone(currentmember.tz" in body, f"{name}.sql view has no players timezone"


def test_the_install_points_each_table_and_view_at_its_own_file():
    cls = {c: f for c, f in startup.CLASSES}
    for name in MIXED:
        if f"empyre.__{name}" in cls:
            assert cls[f"empyre.__{name}"] == f"__{name}.sql", f"empyre.__{name} must load __{name}.sql"
        if f"empyre.{name}" in cls and cls[f"empyre.{name}"] is not None:
            assert cls[f"empyre.{name}"] == f"{name}.sql", f"empyre.{name} must load {name}.sql"
    assert cls.get("empyre.__island") == "__island.sql"
    assert cls.get("empyre.island") == "island.sql"
    assert cls.get("empyre.__shop") == "__shop.sql"
    assert cls.get("empyre.shop") == "shop.sql"
    # The item and stock tables moved to bbsengine6 (shop schema); empyre no longer loads them.
    for gone in ("empyre.__shop_item", "empyre.__shop_storage", "empyre.shop_item", "empyre.shop_storage"):
        assert gone not in cls, f"{gone} is bbsengine6's now"


def test_the_views_come_after_their_tables_in_the_install():
    names = [c for c, _ in startup.CLASSES]
    for view, table in (("empyre.island", "empyre.__island"), ("empyre.player", "empyre.__player")):
        assert names.index(table) < names.index(view)
