"""An island's size in acres, drawn at claim between island.min_acres and island.max_acres (empyre.json)."""

import json
from unittest.mock import patch

import pytest

from empyre.island import discover, lib as islandlib


def _cfg(tmp_path, island):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"island": island}))
    return p


def test_default_bounds_when_config_is_missing(tmp_path):
    assert islandlib.island_acre_bounds(tmp_path / "missing.json") == (500, 5000)


def test_configured_bounds_are_read(tmp_path):
    assert islandlib.island_acre_bounds(_cfg(tmp_path, {"min_acres": 100, "max_acres": 900})) == (100, 900)


def test_min_above_max_is_swapped_so_the_range_is_valid(tmp_path):
    assert islandlib.island_acre_bounds(_cfg(tmp_path, {"min_acres": 900, "max_acres": 100})) == (100, 900)


def test_negative_min_is_floored_at_one_acre(tmp_path):
    lo, hi = islandlib.island_acre_bounds(_cfg(tmp_path, {"min_acres": -5, "max_acres": 10}))
    assert lo == 1 and hi == 10


def test_a_new_island_is_drawn_within_the_bounds(tmp_path):
    p = _cfg(tmp_path, {"min_acres": 100, "max_acres": 120})
    with patch.object(islandlib, "between", side_effect=lambda lo, hi: hi) as b:
        acres = islandlib.draw_island_acres(p)
    b.assert_called_once_with(100, 120)
    assert acres == 120


def test_a_drawn_size_always_lies_in_the_bounds(tmp_path):
    p = _cfg(tmp_path, {"min_acres": 100, "max_acres": 120})
    for _ in range(200):
        assert 100 <= islandlib.draw_island_acres(p) <= 120


def test_new_island_resources_carry_no_acres_key():
    # Acres are a column on the island row, not a resource, so they do not appear in resources.
    assert "acres" not in discover.new_island_resources()


def test_a_claim_takes_its_size_from_the_draw(monkeypatch):
    monkeypatch.setattr(islandlib, "draw_island_acres", lambda path=None: 777)
    assert discover.island_acres_for_claim() == 777
