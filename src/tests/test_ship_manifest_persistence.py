"""The ship manifest is saved through Ship.save, which writes the base table empyre.__ship.

manifest.save wrote through empyre.ship, a non-updatable view, so it could never persist. It had no live callers and was
removed; manifest.load read the same view and was removed with it. Both were dead. The live manifest helpers are
select_item and get_entry, used by unload.
"""

import importlib
import inspect

manifest = importlib.import_module("empyre.ship.manifest")
load_mod = importlib.import_module("empyre.ship.load")


def test_manifest_save_is_gone():
    assert not hasattr(manifest, "save")


def test_manifest_load_is_gone():
    assert not hasattr(manifest, "load")


def test_the_live_manifest_helpers_remain():
    assert callable(manifest.select_item)
    assert callable(manifest.get_entry)


def test_load_does_not_import_the_manifest_module():
    """load.py kept an unused import of the manifest module. ship.manifest (the attribute) is still fine."""
    src = inspect.getsource(load_mod)
    assert "from . import manifest" not in src
    assert "import manifest" not in src


def test_ship_save_writes_the_base_table_not_the_view():
    """The persisted write goes to empyre.__ship, the base table, which Ship.save already uses."""
    lib = importlib.import_module("empyre.ship.lib")
    src = inspect.getsource(lib.Ship.save)
    assert '"empyre.__ship"' in src
