"""Quest text is shown with io.echo_file(), from a real path, not util.filedisplay().

filedisplay() stays as it is for the other callers. echo_file() pages with the terminal's More? prompt. quest_run
must not call filedisplay.
"""

import argparse
import importlib
import inspect
from unittest.mock import MagicMock, patch

qmain = importlib.import_module("empyre.quests.main")
qtext = importlib.import_module("empyre.quests.text")


def test_quest_text_has_a_real_path_for_echo_file():
    with qtext.path_part("hauntedcave", "description") as path:
        assert path is not None
        assert path.exists() and path.suffix == ".md"


def test_a_missing_part_has_no_path():
    with qtext.path_part("birdcity", "fail") as path:
        assert path is None


def test_quest_text_is_shown_through_echo_file_not_filedisplay():
    src = inspect.getsource(qmain.show_part_path)
    assert "echo_file" in src
    assert "filedisplay" not in src
    assert "filedisplay" not in inspect.getsource(qmain)


def test_showing_a_quest_part_calls_echo_file_with_its_path():
    calls = []
    real = qmain.io.echo_file
    with patch.object(qmain.io, "echo_file", side_effect=lambda p, **k: calls.append((p, k))):
        qmain.show_part_path("hauntedcave", "success")
    assert len(calls) == 1
    path, kwargs = calls[0]
    assert str(path).endswith("success.md")
    assert kwargs.get("page_size", 20) > 0


def test_quest_text_pages_with_the_shared_pager_keys():
    """Quests use io.echo_file, so they get the shared pager: space, enter, q and ? are handled by bbsengine6."""
    import bbsengine6.io.pager as pager

    assert pager.handle_key(" ") == pager.NEXT_PAGE
    assert pager.handle_key("KEY_ENTER") == pager.NEXT_LINE
    assert pager.handle_key("q") == pager.QUIT
    assert pager.handle_key("?") == pager.HELP
    assert pager.handle_key("KEY_F1") == pager.HELP
