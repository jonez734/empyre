"""Exploring a sighted island rolls one of six outcomes (archive mdl.emp.delx2.txt:50531-50600, isle1-isle6).

Pure: the outcome table and the effects it returns. The caller applies them. Only the lost colony (outcome 3) adds
serfs as a colony; it is the source of the census "Colony serfs" line.
"""

import importlib
from unittest.mock import patch

explore = importlib.import_module("empyre.island.explore")


def test_there_are_six_outcomes_numbered_one_to_six():
    assert sorted(explore.OUTCOMES) == [1, 2, 3, 4, 5, 6]


def test_outcome_one_is_the_buried_chest_of_90000_gold():
    effect = explore.apply_outcome(1)
    assert effect == {"gold": 90000}


def test_outcome_three_is_the_lost_colony_with_250_serfs():
    effect = explore.apply_outcome(3)
    assert effect["colony_serfs"] == 250


def test_only_the_lost_colony_adds_colony_serfs():
    for n in (1, 2, 4, 5, 6):
        assert explore.apply_outcome(n).get("colony_serfs", 0) == 0, f"outcome {n} must not add serfs"


def test_the_lost_colony_also_grants_soldiers_nobles_and_cannons():
    effect = explore.apply_outcome(3)
    assert effect["soldiers"] == 30
    assert effect["nobles"] == 3
    assert effect["cannons"] == 10


def test_horses_and_timber_outcome_grants_horses_and_timber():
    effect = explore.apply_outcome(5)
    assert effect["horses"] == 100
    assert effect["timber"] == 20


def test_outcome_roll_uses_one_to_six():
    with patch.object(explore, "die", return_value=4) as die:
        n = explore.roll_outcome()
    die.assert_called_once_with(6)
    assert n == 4


def test_unknown_outcome_is_an_error():
    import pytest

    with pytest.raises(ValueError):
        explore.apply_outcome(7)
