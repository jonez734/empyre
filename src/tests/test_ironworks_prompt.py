"""The item prompt: tab completion and resolution of an Iron Works item name, modelled on casino's action completion.

Resolution order: an exact name, then a unique prefix. Several prefix matches are reported and nothing is chosen.
Completion offers the open items whose name starts with the typed text. Items carry no hotkey: a key is menu UI, and
the prompt does not use one.
"""

import importlib

prompt = importlib.import_module("empyre.town.ironworks.main")

ITEMS = [
    {"moniker": "cannonballs"},
    {"moniker": "cannons"},
]


def test_an_exact_name_selects_the_item():
    assert prompt.resolve_item("cannons", ITEMS) == "cannons"


def test_a_name_is_matched_without_regard_to_case():
    assert prompt.resolve_item("CANNONS", ITEMS) == "cannons"


def test_a_unique_prefix_selects_the_item():
    assert prompt.resolve_item("cannonb", ITEMS) == "cannonballs"


def test_an_exact_name_wins_over_a_longer_name_it_prefixes():
    items = [{"moniker": "cannon"}, {"moniker": "cannonballs"}]
    assert prompt.resolve_item("cannon", items) == "cannon"


def test_an_exact_prefix_match_is_confirmed_before_the_shop_uses_it():
    from unittest.mock import MagicMock, patch

    items = [{"moniker": "cannon"}, {"moniker": "cannonballs"}]
    with patch.object(prompt, "open_items", return_value=items), \
            patch.object(prompt.io, "inputstring", return_value="cannon"), \
            patch.object(prompt.io, "inputboolean", return_value=True) as confirm:
        assert prompt.inputshopitemname(MagicMock(), pool=None) == "cannon"
    confirm.assert_called_once_with("Did you mean 'cannon'? [Y/N] ", "Y")


def test_ship_exact_name_is_confirmed_before_the_shipyards_prefix_is_accepted():
    from unittest.mock import MagicMock, patch

    items = [{"moniker": "ship"}, {"moniker": "shipyards"}]
    with patch.object(prompt, "open_items", return_value=items), \
            patch.object(prompt.io, "inputstring", return_value="ship"), \
            patch.object(prompt.io, "inputboolean", return_value=True) as confirm:
        assert prompt.inputshopitemname(MagicMock(), pool=None) == "ship"
    confirm.assert_called_once_with("Did you mean 'ship'? [Y/N] ", "Y")


def test_rejecting_an_exact_prefix_match_cancels_item_selection():
    from unittest.mock import MagicMock, patch

    items = [{"moniker": "ship"}, {"moniker": "shipyards"}]
    with patch.object(prompt, "open_items", return_value=items), \
            patch.object(prompt.io, "inputstring", return_value="ship"), \
            patch.object(prompt.io, "inputboolean", return_value=False), \
            patch.object(prompt.io, "echo"):
        assert prompt.inputshopitemname(MagicMock(), pool=None) is None


def test_an_ambiguous_prefix_selects_nothing_and_reports_the_options():
    result = prompt.resolve_item("cann", ITEMS)
    assert result is None
    assert "cannonballs" in prompt.ambiguity_message("cann", ITEMS)
    assert "cannons" in prompt.ambiguity_message("cann", ITEMS)


def test_a_digit_is_not_a_shortcut_for_an_item():
    """No hotkey exists, so a single digit names nothing: it is an unknown name, not a key press."""
    assert prompt.resolve_item("1", ITEMS) is None
    assert prompt.resolve_item("0", ITEMS) is None


def test_no_match_selects_nothing():
    assert prompt.resolve_item("zzz", ITEMS) is None


def test_empty_input_selects_nothing():
    assert prompt.resolve_item("", ITEMS) is None


def test_completion_offers_items_whose_name_starts_with_the_text():
    assert prompt.get_matches("can", ITEMS) == ["cannonballs", "cannons"]
    assert prompt.get_matches("cannonb", ITEMS) == ["cannonballs"]


def test_completion_does_not_offer_an_item_for_a_digit():
    assert prompt.get_matches("1", ITEMS) == []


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
    rows = [{"moniker": "cannons"}, {"moniker": "cannonballs"}]
    with patch.object(prompt, "open_items", return_value=rows) as load, \
         patch.object(prompt.io, "inputstring", return_value="cannonb") as ask:
        result = prompt.inputshopitemname(MagicMock(), pool=None)
    load.assert_called_once()
    assert result == "cannonballs"
    assert isinstance(ask.call_args.kwargs["completer"], prompt.ItemPromptCompleter)


def test_inputshopitemname_returns_none_when_the_name_is_unknown():
    from unittest.mock import MagicMock, patch
    rows = [{"moniker": "cannons"}]
    with patch.object(prompt, "open_items", return_value=rows), \
         patch.object(prompt.io, "inputstring", return_value="zzz"), \
         patch.object(prompt.io, "echo"):
        assert prompt.inputshopitemname(MagicMock(), pool=None) is None
