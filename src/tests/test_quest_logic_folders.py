"""Quest logic lives in its folder as main.py, the entry point, with the skeleton contract, like town/.

The callbacks name the folder, so module.check resolves empyre.quests.<quest>.main. The bank-routing rule follows the
logic to its new location.
"""

import importlib
import inspect
import pathlib

QUESTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "empyre" / "quests"

RUNNABLE = [
    "raidpiratecamp",
    "hauntedcave",
    "rescuemaidensister",
    "questofgods",
    "evilcult",
    "islandofspice",
    "birdcity",
    "mountainsideship",
    "zircon",
]


def test_each_runnable_quest_has_a_main_entry_point_in_its_folder():
    for name in RUNNABLE:
        assert (QUESTS_DIR / name / "main.py").is_file(), f"{name}/main.py missing"


def test_the_old_top_level_logic_files_are_gone():
    for name in RUNNABLE:
        assert not (QUESTS_DIR / f"{name}.py").exists(), f"{name}.py should have moved into {name}/"


def test_each_entry_point_has_the_skeleton_contract():
    for name in RUNNABLE:
        mod = importlib.import_module(f"empyre.quests.{name}.main")
        for fn in ("init", "access", "buildargs", "main"):
            assert callable(getattr(mod, fn, None)), f"{name}.main has no {fn}"


def test_the_callbacks_name_the_folder_entry_points():
    quests = importlib.import_module("empyre.quests.main")
    table = quests.QUESTS
    for name in RUNNABLE:
        assert table[name]["callback"] == f"{name}.main"


def test_zircon_gift_logic_keeps_its_relative_imports_working():
    """Zircon's gift tables follow the archive: three tiers of five faces, then the extra gifts."""
    mod = importlib.import_module("empyre.quests.zircon.main")
    assert len(mod.TIER1) == len(mod.TIER2) == len(mod.TIER3) == 5
    assert [spec[2] for spec in mod.EXTRA_GIFTS] == ["turns", "exports", "dragons"]


def test_bank_routing_is_checked_in_the_folder_and_cannot_silently_skip():
    """Each runnable quest's main.py must exist, so the bank check in test_quests_bank_routing.py cannot skip.

    Only coin-paying quests need the bank; hauntedcave pays horses, so it is not required to import it.
    """
    for name in RUNNABLE:
        assert (QUESTS_DIR / name / "main.py").is_file(), f"{name}/main.py missing: the bank check must not skip"
    # raidpiratecamp pays through reward.grant, which routes coins via the bank; zircon uses the bank directly.
    reward_src = (QUESTS_DIR / "reward.py").read_text(encoding="utf-8")
    assert "bank.BankService" in reward_src, "reward.grant must route coins through the bank"
    raid_src = (QUESTS_DIR / "raidpiratecamp" / "main.py").read_text(encoding="utf-8")
    assert "reward.grant" in raid_src and '"coins"' in raid_src, "raidpiratecamp must pay coins via reward.grant"
    assert "bank" in (QUESTS_DIR / "zircon" / "main.py").read_text(encoding="utf-8"), "zircon pays coins without the bank"
