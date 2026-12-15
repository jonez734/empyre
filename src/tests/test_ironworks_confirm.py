"""confirm_sale shows the summary and asks yes or no. Only an explicit yes returns True."""

import importlib
from unittest.mock import patch

menu = importlib.import_module("empyre.town.ironworks.string_menu")


def _ask(answer):
    with patch.object(menu.io, "inputboolean", return_value=answer) as ask, patch.object(menu.io, "echo") as echo:
        result = menu.confirm_sale("cannons", 2, 50, 100, "buy")
    return result, ask, echo


def test_a_yes_confirms():
    result, ask, _ = _ask(True)
    assert result is True
    ask.assert_called_once()


def test_a_no_refuses():
    assert _ask(False)[0] is False


def test_a_cancelled_prompt_refuses():
    assert _ask(None)[0] is False


def test_the_summary_shows_the_item_count_unit_price_and_total():
    _, _, echo = _ask(False)
    text = " ".join(str(c.args[0]) for c in echo.call_args_list)
    assert "cannons" in text
    assert "2" in text
    assert "50" in text
    assert "100" in text


def test_the_question_is_a_yes_or_no():
    _, ask, _ = _ask(True)
    question = ask.call_args.args[0].lower()
    assert "confirm?" in question and "(y)n" in question  # yes/no with N as the default (c4605eb wording)
