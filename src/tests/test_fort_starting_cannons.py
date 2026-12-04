"""The number of cannons a new fort starts with, from empyre.json (fort.starting_cannons).

- Default 3 (the archive's cannons per fort) when the key is missing.
- A negative value is read as 0.
- A value above fort.cannon_cap is clamped to the cap, so a new fort never starts over it.
"""

import json

from empyre.fort import lib as fortlib


def _cfg(tmp_path, fort):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"fort": fort}))
    return p


def test_default_is_three_when_the_config_is_missing(tmp_path):
    assert fortlib.fort_starting_cannons(tmp_path / "missing.json") == 3


def test_default_is_three_when_the_key_is_absent(tmp_path):
    assert fortlib.fort_starting_cannons(_cfg(tmp_path, {"cannon_cap": 4})) == 3


def test_the_configured_value_is_used(tmp_path):
    assert fortlib.fort_starting_cannons(_cfg(tmp_path, {"cannon_cap": 4, "starting_cannons": 2})) == 2


def test_a_negative_value_is_read_as_zero(tmp_path):
    assert fortlib.fort_starting_cannons(_cfg(tmp_path, {"cannon_cap": 4, "starting_cannons": -5})) == 0


def test_a_value_above_the_cap_is_clamped_to_the_cap(tmp_path):
    assert fortlib.fort_starting_cannons(_cfg(tmp_path, {"cannon_cap": 4, "starting_cannons": 6})) == 4


def test_new_fort_resources_uses_the_given_count():
    assert fortlib.new_fort_resources(2) == {"cannons": {"value": 2}}


def test_assemble_gives_each_new_fort_the_configured_count(tmp_path, monkeypatch):
    monkeypatch.setattr(fortlib, "fort_starting_cannons", lambda path=None: 2)
    island = {"moniker": "Spice Isle", "resources": {"timber": {"value": 10}}}
    created = []
    assert fortlib.assemble_on_island(island, count=2, existing=[], insert=created.append, starting=2) is True
    assert [f["resources"] for f in created] == [{"cannons": {"value": 2}}, {"cannons": {"value": 2}}]
