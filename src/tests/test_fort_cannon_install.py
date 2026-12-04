"""Installing cannons into a fort, from a ship at that island.

- A fort holds at most FORT_CANNON_CAP cannons, read from the empyre config (JSON key fort.cannon_cap).
- The config defaults to 4 when the key is absent, and is never read as less than 0.
- Cannons installed in a fort count for points.
"""

import json

import pytest

from empyre.fort import lib as fortlib


def test_default_cap_is_four_when_the_config_has_no_key(tmp_path):
    assert fortlib.fort_cannon_cap(tmp_path / "missing.json") == 4


def test_cap_is_read_from_the_json_key(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"fort": {"cannon_cap": 7}}))
    assert fortlib.fort_cannon_cap(p) == 7


def test_a_negative_cap_is_treated_as_zero(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"fort": {"cannon_cap": -3}}))
    assert fortlib.fort_cannon_cap(p) == 0


def test_install_adds_cannons_to_the_fort_up_to_the_cap():
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 3}}}
    manifest = {"cannons": {"value": 2}}
    moved = fortlib.install_cannons(fort, manifest, 1, cap=4)
    assert moved == 1
    assert fort["resources"]["cannons"]["value"] == 4
    assert manifest["cannons"]["value"] == 1


def test_install_refuses_past_the_cap_and_changes_nothing():
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 4}}}
    manifest = {"cannons": {"value": 2}}
    with pytest.raises(ValueError):
        fortlib.install_cannons(fort, manifest, 1, cap=4)
    assert fort["resources"]["cannons"]["value"] == 4
    assert manifest["cannons"]["value"] == 2


def test_install_needs_cannons_aboard():
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 0}}}
    manifest = {"cannons": {"value": 1}}
    with pytest.raises(ValueError):
        fortlib.install_cannons(fort, manifest, 2, cap=4)
    assert manifest["cannons"]["value"] == 1


def test_cannons_in_forts_count_for_points():
    from types import SimpleNamespace

    from empyre import player as libplayer

    base = SimpleNamespace(
        land=0, coins=0, palaces=0, nobles=0, markets=0, mills=0, shipyards=0,
        stables=0, serfs=0, islandserfs=0,
    )
    before = libplayer.calculatepoints(base, forts=0, cannons=0)
    after = libplayer.calculatepoints(base, forts=0, cannons=20)
    # Cannons weigh the same as forts: one point per ten, so twenty cannons add two.
    assert after == before + 2
