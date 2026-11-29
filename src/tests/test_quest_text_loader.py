"""Quest text is read from each quest's own folder as markdown, through one loader.

The loader returns None for a part that does not exist (so a quest without a fail text shows the generic message),
and it never reads the old empyre/data text files.
"""

import importlib

loader = importlib.import_module("empyre.quests.text")


def test_description_is_read_from_the_quest_folder():
    text = loader.read("hauntedcave", "description")
    assert text is not None and "horses" in text


def test_success_is_read_from_the_quest_folder():
    text = loader.read("hauntedcave", "success")
    assert text is not None and "30 horses" in text


def test_a_missing_part_returns_none_not_an_error():
    assert loader.read("birdcity", "fail") is None


def test_an_unknown_quest_returns_none():
    assert loader.read("nosuchquest", "description") is None


def test_the_loader_does_not_read_the_old_data_files():
    import inspect

    src = inspect.getsource(loader)
    assert "empyre.data" not in src
    assert "data.get" not in src


def test_only_the_three_part_names_are_accepted():
    import pytest

    with pytest.raises(ValueError):
        loader.read("hauntedcave", "intro")
