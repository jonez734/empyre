"""The per-island census for the end of turn report (handbook/todo/island-census.md).

The census is a pure function of an island's serfs and its round inputs, so these tests need no database. Random draws
are pinned through dice.fraction_of_one so each figure is exact.
"""

import importlib
from unittest.mock import patch

import pytest

census = importlib.import_module("empyre.census")


def pin(value):
    """Pin fraction_of_one() to ``value`` (a float in [0, 1))."""
    return patch.object(census, "fraction_of_one", return_value=value)


def test_island_births_use_the_island_formula():
    # archive z(4): int(rnd(1) * (x(20)/12) + 10)
    with pin(0.5):
        births = census.island_births(serfs=1200)
    assert births == int(0.5 * (1200 // 12) + 10)


def test_island_deaths_use_the_island_formula():
    # archive z(2): int(rnd(1) * (x(20)/12) + 10) -- the island divisor is 12, not the mainland's 10
    with pin(0.5):
        deaths = census.island_deaths(serfs=1200)
    assert deaths == int(0.5 * (1200 // 12) + 10)


def test_island_census_has_no_immigration_or_starvation():
    result = census.island_census(serfs=1200)
    assert "immigration" not in result
    assert "starved" not in result


def test_island_net_is_births_minus_deaths():
    with pin(0.25):
        result = census.island_census(serfs=600)
    assert result["net"] == result["births"] - result["deaths"]


def test_island_census_reports_start_and_end_serfs():
    with pin(0.0):
        result = census.island_census(serfs=600)
    assert result["start"] == 600
    assert result["end"] == 600 + result["net"]


def test_captured_and_colony_are_separate_lines_not_births():
    with pin(0.0):
        result = census.island_census(serfs=600, captured=40, colony=250)
    assert result["captured"] == 40
    assert result["colony"] == 250
    assert result["births"] == int(0.0 * (600 // 12) + 10)


def test_captured_and_colony_move_end_serfs():
    with pin(0.0):
        result = census.island_census(serfs=600, captured=40, colony=250)
    assert result["end"] == 600 + result["births"] - result["deaths"] + 40 + 250


def test_a_fresh_island_with_no_serfs_has_only_the_fixed_part():
    with pin(0.0):
        result = census.island_census(serfs=0)
    assert result["births"] == 10
    assert result["deaths"] == 10


def test_totals_are_the_sum_of_the_islands():
    with pin(0.5):
        islands = [
            census.island_census(serfs=600, moniker="island-a"),
            census.island_census(serfs=1200, captured=5, moniker="island-b"),
        ]
    total = census.total(islands)
    assert total["births"] == sum(i["births"] for i in islands)
    assert total["deaths"] == sum(i["deaths"] for i in islands)
    assert total["captured"] == 5
    assert total["start"] == 1800
    assert total["end"] == sum(i["end"] for i in islands)


def test_total_of_no_islands_is_empty():
    assert census.total([]) is None


def test_report_lines_list_each_island_then_a_total():
    with pin(0.0):
        islands = [census.island_census(serfs=600, moniker="island-a")]
    lines = census.render(islands)
    assert lines[0].startswith("island-a")
    assert any(line.strip().startswith("Total") for line in lines)


def test_no_island_section_when_player_has_no_islands():
    assert census.render([]) == []


def test_render_names_every_metric():
    with pin(0.0):
        islands = [census.island_census(serfs=600, moniker="island-a", captured=3, colony=2)]
    text = "\n".join(census.render(islands))
    for label in ("Serfs at start", "Newborn serfs", "Natural deaths", "Captured serfs", "Colony serfs", "Serfs at end"):
        assert label in text
