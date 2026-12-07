"""Quests are a sibling package, one folder per menu item, like town/.

Each folder holds 1 to 3 markdown files: description.md (always), success.md and fail.md (where the archive has text).
Only quests with reward logic are runnable; the rest are shown as not yet available.
"""

import importlib
import pathlib
import re

QUESTS_DIR = pathlib.Path(__file__).resolve().parents[1] / "empyre" / "quests"

# Menu title order, from archive/empire6/emp.menu5.txt, named after the menu title.
QUEST_FOLDERS = [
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

# Quests with reward logic in code. Only these are runnable.
RUNNABLE = {"raidpiratecamp", "hauntedcave", "rescuemaidensister", "questofgods", "evilcult", "islandofspice", "birdcity", "mountainsideship", "zircon", "mermaid"}

# Folders whose archive text includes a success (win) and a fail text. Zircon's fail is the archive's zircon-lose.
HAS_SUCCESS = {"raidpiratecamp", "hauntedcave", "rescuemaidensister", "questofgods", "evilcult", "islandofspice",
               "birdcity", "mountainsideship"}
HAS_FAIL = {"zircon"}


def test_each_quest_is_a_folder_with_a_description():
    for name in QUEST_FOLDERS:
        folder = QUESTS_DIR / name
        assert folder.is_dir(), f"missing quest folder: {name}"
        assert (folder / "description.md").is_file(), f"{name} has no description.md"


def test_quest_folders_hold_only_the_allowed_markdown_files():
    allowed = {"description.md", "success.md", "fail.md", "__init__.py"}
    for name in QUEST_FOLDERS:
        folder = QUESTS_DIR / name
        extra = {p.name for p in folder.iterdir() if p.is_file() and p.suffix in (".txt", ".md")} - allowed
        assert extra == set(), f"{name} has unexpected text files: {sorted(extra)}"


def test_success_and_fail_files_exist_where_the_archive_has_text():
    for name in QUEST_FOLDERS:
        folder = QUESTS_DIR / name
        assert (folder / "success.md").is_file() == (name in HAS_SUCCESS), f"success.md for {name}"
        assert (folder / "fail.md").is_file() == (name in HAS_FAIL), f"fail.md for {name}"


def test_no_quest_text_is_empty():
    for path in QUESTS_DIR.glob("*/*.md"):
        assert path.stat().st_size > 0, f"{path.relative_to(QUESTS_DIR)} is empty"


def test_only_quests_with_logic_are_runnable():
    """The quest table is a module-level QUESTS mapping, so the runnable set is read from data, not source text."""
    quests = importlib.import_module("empyre.quests.main")
    table = quests.QUESTS
    runnable = {k for k, v in table.items() if v.get("callback") is not None}
    assert runnable == RUNNABLE


def test_a_disabled_quest_is_listed_as_not_yet_available():
    quests = importlib.import_module("empyre.quests.main")
    src = open(quests.__file__, encoding="utf-8").read()
    assert "not yet available" in src


def test_the_menu_title_typo_is_gone():
    src = open(importlib.import_module("empyre.quests.main").__file__, encoding="utf-8").read()
    assert "rescuemaindenssister" not in src


def test_quest_package_data_ships_the_markdown():
    pyproject = (QUESTS_DIR.parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert "quests/*/*.md" in pyproject
