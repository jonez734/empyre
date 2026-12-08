"""The item prompt: tab completion and resolution of an Iron Works item name, modelled on casino's action completion.

Resolution order: an exact hotkey, then an exact name, then a unique prefix. Several prefix matches are reported and
nothing is chosen. Completion offers the open items whose name starts with the typed text, or whose hotkey matches.
"""

import importlib

prompt = importlib.import_module("empyre.town.ironworks_prompt")

ITEMS = [
    {"moniker": "cannonballs", "hotkey": "0"},
    {"moniker": "cannons", "hotkey": "1"},
]


def test_an_exact_hotkey_selects_the_item():
    assert prompt.resolve("0", ITEMS) == "cannonballs"
    assert prompt.resolve("1", ITEMS) == "cannons"


def test_an_exact_name_selects_the_item():
    assert prompt.resolve("cannons", ITEMS) == "cannons"


def test_a_name_is_matched_without_regard_to_case():
    assert prompt.resolve("CANNONS", ITEMS) == "cannons"


def test_a_unique_prefix_selects_the_item():
    assert prompt.resolve("cannonb", ITEMS) == "cannonballs"


def test_an_exact_name_wins_over_a_longer_name_it_prefixes():
    items = [{"moniker": "cannon", "hotkey": "2"}, {"moniker": "cannonballs", "hotkey": "0"}]
    assert prompt.resolve("cannon", items) == "cannon"


def test_an_ambiguous_prefix_selects_nothing_and_reports_the_options():
    items = [{"moniker": "cannons", "hotkey": "1"}, {"moniker": "cannonballs", "hotkey": "0"}]
    result = prompt.resolve("cann", items)
    assert result is None
    assert "cannonballs" in prompt.ambiguity_message("cann", items)
    assert "cannons" in prompt.ambiguity_message("cann", items)


def test_no_match_selects_nothing():
    assert prompt.resolve("zzz", ITEMS) is None


def test_empty_input_selects_nothing():
    assert prompt.resolve("", ITEMS) is None


def test_completion_offers_items_whose_name_starts_with_the_text():
    assert prompt.get_matches("can", ITEMS) == ["cannonballs", "cannons"]
    assert prompt.get_matches("cannonb", ITEMS) == ["cannonballs"]


def test_completion_offers_the_item_for_a_matching_hotkey():
    assert prompt.get_matches("1", ITEMS) == ["cannons"]


def test_completion_with_no_text_offers_every_item():
    assert prompt.get_matches("", ITEMS) == ["cannonballs", "cannons"]


def test_completion_offers_nothing_for_an_unknown_prefix():
    assert prompt.get_matches("zz", ITEMS) == []


def test_the_common_prefix_is_what_tab_fills_in():
    assert prompt.common_prefix(["cannonballs", "cannons"]) == "cannon"
    assert prompt.common_prefix(["cannonballs"]) == "cannonballs"
    assert prompt.common_prefix([]) == ""


def test_inputshopitemname_reads_only_open_items_and_returns_the_resolved_name():
    from unittest.mock import MagicMock, patch
    rows = [{"moniker": "cannons", "hotkey": "1"}, {"moniker": "cannonballs", "hotkey": "0"}]
    with patch.object(prompt, "open_items", return_value=rows) as load, \
         patch.object(prompt.io, "inputstring", return_value="0") as ask:
        result = prompt.inputshopitemname(MagicMock(), pool=None)
    load.assert_called_once()
    assert result == "cannonballs"
    assert isinstance(ask.call_args.kwargs["completer"], prompt.ItemPromptCompleter)


def test_inputshopitemname_returns_none_when_the_name_is_unknown():
    from unittest.mock import MagicMock, patch
    rows = [{"moniker": "cannons", "hotkey": "1"}]
    with patch.object(prompt, "open_items", return_value=rows), \
         patch.object(prompt.io, "inputstring", return_value="zzz"), \
         patch.object(prompt.io, "echo"):
        assert prompt.inputshopitemname(MagicMock(), pool=None) is None
