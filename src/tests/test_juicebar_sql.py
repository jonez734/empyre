"""The juice bar reads the mercenary view empyre.mercs. Both of its queries must use it; none may name the retired empyre.n."""

import inspect
import re

from empyre.town import juicebar


def test_no_juicebar_query_names_the_retired_group_table():
    src = inspect.getsource(juicebar)
    assert not re.search(r"from empyre\.n\b", src), "juicebar still reads empyre.n"


def test_both_juicebar_queries_read_the_mercs_view():
    src = inspect.getsource(juicebar)
    assert src.count("from empyre.mercs") >= 2


def test_mercs_is_installed_with_its_view():
    startup = __import__("importlib").import_module("empyre.startup.main")

    classes = [c for c, _ in startup.CLASSES]
    assert "empyre.__mercs" in classes
    assert "empyre.mercs" in classes


def test_mercs_hiredby_matches_the_player_moniker_type():
    # The foreign key needs the same type as empyre.__player.moniker (citext). A text column fails to create it.
    from pathlib import Path

    sql = (Path(__file__).resolve().parents[1] / "empyre" / "sql" / "__mercs.sql").read_text(encoding="utf-8")
    assert "hiredbymoniker citext" in sql
