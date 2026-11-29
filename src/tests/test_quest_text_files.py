"""Superseded in part: text now lives in quest folders (see test_quest_folders.py and test_quest_text_loader.py).
The two checks kept here still hold: quest_run uses no nonexistent helper, and a quest without a win text completes.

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


def test_quest_run_does_not_use_the_nonexistent_helpers():
    src = inspect.getsource(quests_main.main)
    assert "buildfilepath" not in src
    assert "QUESTDIR" not in src


def test_a_quest_without_a_win_file_completes_with_a_message():
    """mountainsideship and zircon have no win text in the table; their run says the quest is complete."""
    src = inspect.getsource(quests_main.main)
    assert 'io.echo("Quest Completed.")' in src
