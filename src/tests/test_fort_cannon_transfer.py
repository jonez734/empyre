"""Moving cannons between a ship's manifest and a fort at an island, against the database.

- install: a ship at island:<name> puts cannons into one of that island's forts, up to fort.cannon_cap.
- remove: a fort's cannons go onto the ship's manifest.
Both are all-or-nothing: a refused transfer changes neither the ship nor the fort.
"""

import argparse
from types import SimpleNamespace

import pytest

from empyre.fort import lib as fortlib


class FakeDB:
    """Holds one ship manifest and the fort rows, and applies the transfer the way the SQL does."""

    def __init__(self, manifest, forts):
        self.manifest = manifest
        self.forts = forts  # moniker -> resources dict
        self.log = []


def test_install_moves_cannons_from_the_manifest_into_the_fort():
    manifest = {"cannons": {"value": 3}}
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 1}}}
    fortlib.install_cannons(fort, manifest, 2, cap=4)
    assert manifest["cannons"]["value"] == 1
    assert fort["resources"]["cannons"]["value"] == 3


def test_remove_moves_cannons_from_the_fort_onto_the_manifest():
    manifest = {"cannons": {"value": 0}}
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 3}}}
    fortlib.load_cannons_to_manifest(fort, manifest, 2)
    assert manifest["cannons"]["value"] == 2
    assert fort["resources"]["cannons"]["value"] == 1


def test_a_refused_install_changes_nothing():
    manifest = {"cannons": {"value": 1}}
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 4}}}
    with pytest.raises(ValueError):
        fortlib.install_cannons(fort, manifest, 1, cap=4)
    assert manifest["cannons"]["value"] == 1
    assert fort["resources"]["cannons"]["value"] == 4


def test_the_transfer_writes_the_fort_and_the_manifest_together(monkeypatch):
    """The database step writes both sides in one transaction: the fort row and the ship's manifest."""
    written = []

    def fake_write(args, shipmoniker, fort_moniker, manifest, fort_resources, **kw):
        written.append((shipmoniker, fort_moniker, manifest, fort_resources))

    monkeypatch.setattr(fortlib, "_write_transfer", fake_write)
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda *a, **k: True)
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "p1")
    manifest = {"cannons": {"value": 3}}
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 1}}}
    fortlib.transfer_install(argparse.Namespace(), "s1", "Spice Isle", fort, manifest, 2, cap=4, playermoniker="p1", pool=None)
    assert written == [("s1", "Spice Isle #1", {"cannons": {"value": 1}}, {"cannons": {"value": 3}})]


def test_a_transfer_to_a_fort_not_on_this_island_is_refused(monkeypatch):
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda args, fort_moniker, islandmoniker, **kw: False)
    with pytest.raises(ValueError):
        fortlib.transfer_install(
            argparse.Namespace(), "s1", "Spice Isle", {"moniker": "Other #1", "resources": {}}, {"cannons": {"value": 2}},
            1, cap=4, pool=None,
        )


def test_transfer_remove_moves_cannons_from_the_fort_to_the_ship(monkeypatch):
    written = []
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda *a, **k: True)
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "p1")
    monkeypatch.setattr(fortlib, "_write_transfer", lambda args, s, f, m, r, **kw: written.append((s, f, m, r)))
    manifest = {"cannons": {"value": 0}}
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 3}}}
    moved = fortlib.transfer_remove(argparse.Namespace(), "s1", "Spice Isle", fort, manifest, 2, playermoniker="p1", pool=None)
    assert moved == 2
    assert written == [("s1", "Spice Isle #1", {"cannons": {"value": 2}}, {"cannons": {"value": 1}})]


def test_transfer_remove_refused_off_the_island_writes_nothing(monkeypatch):
    written = []
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda *a, **k: False)
    monkeypatch.setattr(fortlib, "_write_transfer", lambda *a, **k: written.append(1))
    with pytest.raises(ValueError):
        fortlib.transfer_remove(argparse.Namespace(), "s1", "Spice Isle", {"moniker": "X", "resources": {"cannons": {"value": 3}}}, {"cannons": {"value": 0}}, 1, pool=None)
    assert written == []
