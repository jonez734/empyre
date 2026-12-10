"""items/ was consolidated into fort/cannonball.py. This guards against re-adding it."""

import importlib
from pathlib import Path

import pytest


def test_the_items_package_does_not_exist_on_disk():
    root = Path(__file__).resolve().parents[1] / "empyre"
    assert not (root / "items").exists()


def test_empyre_items_does_not_import():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("empyre.items")


def test_the_cannonball_rules_are_in_the_fort_package():
    cb = importlib.import_module("empyre.fort.cannonball")
    assert callable(cb.fire) and callable(cb.defence_cannonballs) and callable(cb.install_amount)
