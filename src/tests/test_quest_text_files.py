"""Every quest text file the quest table names exists in empyre/data, and the quest run opens each through data.get.

Regressions: the table asked for names that were not on disk (missing the quest- prefix or absent), and quest_run called
util.buildfilepath and libempyre.QUESTDIR, which do not exist, so win and fail raised AttributeError.
"""

import importlib
import inspect
import pathlib
import re

quests_main = importlib.import_module("empyre.quests.main")
DATA = pathlib.Path(__file__).resolve().parents[1] / "empyre" / "data"

NAME_RE = re.compile(r'"([A-Za-z0-9_\-]+\.txt)"')


def _named_files():
    src = inspect.getsource(quests_main.main)
    return sorted(set(NAME_RE.findall(src)))


def test_every_named_quest_file_exists_in_the_data_package():
    missing = [n for n in _named_files() if not (DATA / n).exists()]
    assert missing == [], f"quest files named in quests/main.py but absent from empyre/data: {missing}"


def test_quest_run_does_not_use_the_nonexistent_helpers():
    src = inspect.getsource(quests_main.main)
    assert "buildfilepath" not in src
    assert "QUESTDIR" not in src


def test_quest_run_reads_intro_win_and_fail_through_one_data_get_helper():
    """All three reads go through show_text, the one place that opens a quest file with data.get."""
    src = inspect.getsource(quests_main.main)
    assert src.count("show_text(quest[") == 3
    assert src.count("data.get(") == 1


def test_a_quest_without_a_win_file_completes_with_a_message():
    """mountainsideship and zircon have no win text in the table; their run says the quest is complete."""
    src = inspect.getsource(quests_main.main)
    assert 'io.echo("Quest Completed.")' in src
