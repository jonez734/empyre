"""market.seed in empyre.json sets the market's stock; a missing key falls back to the code default."""

import json

from empyre.market import seed as market_seed


def test_the_configured_stock_is_read(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"market": {"seed": {"horses": 7, "timber": 9, "foundries": 3}}}), encoding="utf-8")
    got = market_seed.seed_stock(p)
    assert got["horses"] == 7
    assert got["timber"] == 9
    assert got["foundries"] == 3


def test_a_missing_key_uses_the_code_default(tmp_path):
    p = tmp_path / "empyre.json"
    p.write_text(json.dumps({"market": {"seed": {"horses": 7}}}), encoding="utf-8")
    got = market_seed.seed_stock(p)
    assert got["grain"] == market_seed.DEFAULT_SEED["grain"]
    assert got["spices"] == 0


def test_a_missing_file_uses_every_code_default(tmp_path):
    got = market_seed.seed_stock(tmp_path / "absent.json")
    assert got == market_seed.DEFAULT_SEED


def test_the_repo_config_matches_the_approved_seed():
    from pathlib import Path
    repo = Path(__file__).resolve().parents[2] / "empyre.json"
    got = market_seed.seed_stock(repo)
    assert got == {
        "grain": 20000,
        "horses": 100,
        "timber": 1000,
        "spices": 0,
        "lumber": 0,
        "foundries": 400,
        "mills": 500,
        "markets": 500,
    }
