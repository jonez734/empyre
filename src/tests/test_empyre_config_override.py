"""An ``empyre`` section in zoid6.json overrides the same keys in empyre.json (handbook/todo/sawmill.md, step 9).

A key missing from zoid6.json falls back to empyre.json, and a key missing from both falls back to the code default.
"""

import json

from empyre import buildings


def _write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_an_override_in_zoid6_wins_over_empyre_json(tmp_path):
    empyre = _write(tmp_path / "empyre.json", {"bank": {"credit_to_coin_rate": 3}})
    zoid6 = _write(tmp_path / "zoid6.json", {"empyre": {"bank": {"credit_to_coin_rate": 7}}})
    assert buildings.credit_to_coin_rate(empyre, zoid6_path=zoid6) == 7


def test_a_key_missing_from_the_override_falls_back_to_empyre_json(tmp_path):
    empyre = _write(tmp_path / "empyre.json", {"bank": {"credit_to_coin_rate": 4, "building_seed_credits": 500}})
    zoid6 = _write(tmp_path / "zoid6.json", {"empyre": {"bank": {"credit_to_coin_rate": 9}}})
    assert buildings.building_seed_credits(empyre, zoid6_path=zoid6) == 500


def test_a_missing_zoid6_file_uses_empyre_json(tmp_path):
    empyre = _write(tmp_path / "empyre.json", {"bank": {"credit_to_coin_rate": 5}})
    assert buildings.credit_to_coin_rate(empyre, zoid6_path=tmp_path / "absent.json") == 5


def test_a_key_in_neither_file_uses_the_code_default(tmp_path):
    empyre = _write(tmp_path / "empyre.json", {})
    zoid6 = _write(tmp_path / "zoid6.json", {})
    assert buildings.building_seed_credits(empyre, zoid6_path=zoid6) == 3333


def test_packaged_zoid6_config_does_not_depend_on_package_file(monkeypatch, tmp_path):
    import zoid6
    from zoid6.api import handler

    empyre = _write(tmp_path / "empyre.json", {"bank": {"credit_to_coin_rate": 3}})
    zoid6_config = _write(tmp_path / "zoid6.json", {"empyre": {"bank": {"credit_to_coin_rate": 8}}})
    monkeypatch.setattr(zoid6, "__file__", None, raising=False)
    monkeypatch.setattr(handler, "get_bundled_config_path", lambda: str(zoid6_config))

    assert buildings.credit_to_coin_rate(empyre) == 8
