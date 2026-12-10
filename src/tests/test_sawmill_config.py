"""Config keys for the sawmill and the building seed (handbook/todo/sawmill.md, step 1).

Each key is read from empyre.json with a code default, so a missing key still works.
"""

import json
from pathlib import Path

from empyre import buildings


def _cfg(tmp_path, data):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_the_credit_rate_defaults_to_three(tmp_path):
    assert buildings.credit_to_coin_rate(_cfg(tmp_path, {})) == 3


def test_the_credit_rate_is_read_from_config(tmp_path):
    assert buildings.credit_to_coin_rate(_cfg(tmp_path, {"bank": {"credit_to_coin_rate": 4}})) == 4


def test_the_building_seed_defaults_to_3333_credits(tmp_path):
    assert buildings.building_seed_credits(_cfg(tmp_path, {})) == 3333


def test_the_building_seed_is_read_from_config(tmp_path):
    assert buildings.building_seed_credits(_cfg(tmp_path, {"bank": {"building_seed_credits": 100}})) == 100


def test_the_sawmill_recipe_defaults_to_two_logs_for_one_lumber(tmp_path):
    recipe = buildings.recipe("sawmill", _cfg(tmp_path, {}))
    assert recipe["input"] == {"timber": 2}
    assert recipe["output"] == {"lumber": 1}


def test_the_sawmill_cap_per_owner_per_island_defaults_to_one(tmp_path):
    assert buildings.cap_per_owner_per_island("sawmill", _cfg(tmp_path, {})) == 1


def test_a_partial_config_falls_back_per_key(tmp_path):
    cfg = _cfg(tmp_path, {"buildings": {"sawmill": {"cap_per_owner_per_island": 3}}})
    assert buildings.cap_per_owner_per_island("sawmill", cfg) == 3
    assert buildings.recipe("sawmill", cfg)["input"] == {"timber": 2}


def test_the_repo_config_carries_the_approved_values():
    repo = Path(__file__).resolve().parents[2] / "empyre.json"
    assert buildings.credit_to_coin_rate(repo) == 3
    assert buildings.building_seed_credits(repo) == 3333
    assert buildings.recipe("sawmill", repo) == {"input": {"timber": 2}, "output": {"lumber": 1}}
    assert buildings.cap_per_owner_per_island("sawmill", repo) == 1
