"""The install re-applies view definitions, so a changed view reaches an existing database.

The class step skips a class that already exists, so a changed view file never ran on a live database. The install now
re-applies the view files that are safe to re-run (``create or replace view``, which only appends columns).
"""

import importlib
import inspect

startup = __import__("importlib").import_module("empyre.startup.main")


def test_the_building_view_is_in_the_reapply_list():
    assert ("empyre.building", "building.sql") in importlib.import_module("empyre.install.objects").REAPPLY_VIEWS


def test_every_reapplied_view_file_is_create_or_replace():
    from pathlib import Path
    sql = Path(startup.__file__).resolve().parent.parent / "sql"
    for cls, name in importlib.import_module("empyre.install.objects").REAPPLY_VIEWS:
        text = (sql / name).read_text(encoding="utf-8")
        assert "create or replace view" in text.lower(), name


def test_objects_step_reapplies_views_after_the_classes_and_before_the_owner_move():
    src = inspect.getsource(importlib.import_module("empyre.install.objects").main)
    assert src.index("CLASSES") < src.index("_reapply_views(args, conn)") < src.index("_move_to_owner(conn)")
