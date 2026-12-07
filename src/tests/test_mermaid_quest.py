"""The mermaid quest: a d20 gate (won on 1-5, the archive's rule for the early quests). Success pays 10 tons of timber
from the wrecks and 5,000 gold through the bank. Failure grants nothing."""

from unittest.mock import patch

from empyre.quests.mermaid import main as mermaid
from empyre.quests import reward


def test_the_gate_is_a_d20_won_on_one_to_five():
    assert mermaid.SPEC_DICE == [(20, 1)]
    assert mermaid.WIN_AT_OR_BELOW == 5


def test_success_grants_ten_tons_of_timber_and_five_thousand_gold(test_args):
    player = object()
    granted = []
    with patch.object(mermaid.roll, "attempt", return_value=True), \
         patch.object(mermaid.reward, "grant", side_effect=lambda a, p, res, amt, desc: granted.append((res, amt))):
        assert mermaid.main(test_args, player=player) is True
    assert ("timber", 10) in granted
    assert ("coins", 5000) in granted


def test_failure_grants_nothing(test_args):
    granted = []
    with patch.object(mermaid.roll, "attempt", return_value=False), \
         patch.object(mermaid.reward, "grant", side_effect=lambda *a: granted.append(a)):
        assert mermaid.main(test_args, player=object()) is False
    assert granted == []


def test_no_player_is_refused(test_args):
    assert mermaid.main(test_args) is False


def test_the_quest_is_in_the_quest_menu_as_runnable():
    import importlib

    quests_main = importlib.import_module("empyre.quests.main")

    assert "mermaid" in quests_main.QUESTS
    assert quests_main.QUESTS["mermaid"]["callback"] == "mermaid.main"


def test_the_quest_text_parts_all_load():
    from empyre.quests import text

    for part in ("description", "success", "fail"):
        assert text.read("mermaid", part).strip()
