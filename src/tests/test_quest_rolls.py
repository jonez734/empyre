"""Quest success rolls and rewards follow the archive (archive/empire6/mdl.emp.delx3.txt and win*.txt).

The probabilities are exact, from the dice, so no test rolls to check them. Rewards are pinned to the archive figure
each quest uses.
"""

import importlib
from fractions import Fraction
from unittest.mock import MagicMock, patch

import pytest

from empyre import dice
from empyre.quests import roll

# Quests 1-8 gate: mdl.emp.delx3.txt:50419, int(rnd*20)+1 > 5 fails, so a d20 won on 1-5.
ARCHIVE_GATE = ([(20, 1)], 5)


def test_the_quest_gate_is_a_quarter_chance():
    assert roll.win_probability(*ARCHIVE_GATE) == Fraction(1, 4)


def test_zircon_gift_roll_is_nine_in_twenty():
    # mdl.emp.delx3.txt:50585 usr(40)+1 < 19: a gift on 1-18 of 40.
    assert roll.win_probability([(40, 1)], 18) == Fraction(9, 20)


def test_zircon_enrage_roll_is_two_in_fifteen():
    # mdl.emp.delx3.txt:50780 usr(30)+1 > 4 is not enraged; enraged on 1-4 of 30.
    assert roll.win_probability([(30, 1)], 4) == Fraction(2, 15)


def test_zircon_extra_gifts_are_three_in_twenty_and_three_in_fifty():
    # delx3.txt:50740 and :50760 use usr(20)+1 > 3; :50765 uses usr(50)+1 > 3.
    assert roll.win_probability([(20, 1)], 3) == Fraction(3, 20)
    assert roll.win_probability([(50, 1)], 3) == Fraction(3, 50)


def test_two_dice_sum_is_counted_across_all_faces():
    assert roll.win_probability([(6, 2)], 7) == Fraction(21, 36)


def test_roll_total_uses_util_diceroll_for_one_die():
    with patch("empyre.quests.roll.util.diceroll", return_value=4) as dr:
        assert roll.roll_total([(20, 1)]) == 4
    dr.assert_called_once_with(20)


def test_roll_total_sums_a_multi_die_group():
    with patch("empyre.quests.roll.util.diceroll", return_value=[2, 5]) as dr:
        assert roll.roll_total([(6, 2)]) == 7
    dr.assert_called_once_with(6, 2, "list")


def test_attempt_is_a_win_at_or_below_the_threshold(test_args):
    player = MagicMock()
    with patch("empyre.quests.roll.util.diceroll", return_value=5), \
         patch("empyre.quests.roll.member.checkflag", return_value=False):
        assert roll.attempt(test_args, *ARCHIVE_GATE) is True
    with patch("empyre.quests.roll.util.diceroll", return_value=6), \
         patch("empyre.quests.roll.member.checkflag", return_value=False):
        assert roll.attempt(test_args, *ARCHIVE_GATE) is False


def test_a_non_sysop_gets_no_override_prompt(test_args):
    with patch("empyre.quests.roll.util.diceroll", return_value=20), \
         patch("empyre.quests.roll.member.checkflag", return_value=False), \
         patch("empyre.quests.roll.io.inputboolean") as prompt:
        assert roll.attempt(test_args, *ARCHIVE_GATE) is False
    prompt.assert_not_called()


def test_a_sysop_is_prompted_and_the_answer_overrides_the_roll(test_args):
    with patch("empyre.quests.roll.util.diceroll", return_value=20), \
         patch("empyre.quests.roll.member.checkflag", return_value=True), \
         patch("empyre.quests.roll.io.inputboolean", return_value=True) as prompt:
        assert roll.attempt(test_args, *ARCHIVE_GATE) is True
    prompt.assert_called_once()


# Each quest: (module, reward resource, amount, archive source). Pinned to the figure the code uses.
REWARDS = [
    ("empyre.quests.rescuemaidensister.main", "timber", 15, "win3.txt"),
    ("empyre.quests.questofgods.main", "grain", 30000, "delx3.txt:50530"),
    ("empyre.quests.evilcult.main", "land", 4000, "win5.txt"),
    ("empyre.quests.islandofspice.main", "spices", 20, "delx3.txt:50550"),
    ("empyre.quests.birdcity.main", "nobles", 4, "win7.txt"),
    ("empyre.quests.mountainsideship.main", "cannons", 6, "win8.txt"),
]


@pytest.mark.parametrize("modname,resource,amount,source", REWARDS)
def test_a_won_quest_grants_its_archive_reward(modname, resource, amount, source, test_args):
    mod = importlib.import_module(modname)
    player = MagicMock(**{resource: 0})
    player.getresource.return_value = {"singular": resource, "plural": resource, "emoji": ""}
    with patch.object(mod.roll, "attempt", return_value=True), \
         patch("empyre.quests.reward.io.echo"), \
         patch("empyre.quests.reward.util.pluralize", return_value="x"):
        assert mod.main(test_args, player=player) is True
    assert getattr(player, resource) == amount, source


@pytest.mark.parametrize("modname,resource,amount,source", REWARDS)
def test_a_lost_quest_grants_nothing(modname, resource, amount, source, test_args):
    mod = importlib.import_module(modname)
    player = MagicMock(**{resource: 0})
    with patch.object(mod.roll, "attempt", return_value=False), \
         patch("empyre.quests.reward.io.echo"):
        assert mod.main(test_args, player=player) is False
    assert getattr(player, resource) == 0


def test_each_quest_uses_the_archive_gate():
    for modname, *_ in REWARDS + [("empyre.quests.hauntedcave.main",), ("empyre.quests.raidpiratecamp.main",)]:
        mod = importlib.import_module(modname)
        assert mod.SPEC_DICE == [(20, 1)], modname
        assert mod.WIN_AT_OR_BELOW == 5, modname


def test_dice_helpers_return_the_archive_ranges():
    with patch("empyre.dice.util.diceroll", return_value=1):
        assert dice.between(2, 4) == 2
        assert dice.fraction(5) == 0
    with patch("empyre.dice.util.diceroll", return_value=5):
        assert dice.between(2, 4) == 2 + 5 - 1
        assert dice.fraction(5) == 4


def test_between_rejects_an_empty_range():
    with pytest.raises(ValueError):
        dice.between(3, 2)


def test_fraction_of_zero_is_zero():
    assert dice.fraction(0) == 0
