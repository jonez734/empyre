"""The history view (handbook/todo/history-view.md).

The access rule is the point: a non-sysop is never prompted for a moniker and always sees their own history. The pure
functions here make that decision without a database.
"""

import importlib
from unittest.mock import MagicMock, patch

hv = importlib.import_module("empyre.history_view")


def test_a_non_sysop_is_never_prompted_for_a_moniker():
    with patch.object(hv, "is_sysop", return_value=False), patch.object(hv.io, "inputstring") as prompt:
        subject = hv.resolve_subject(MagicMock(), current="zz_me")
    prompt.assert_not_called()
    assert subject == "zz_me"


def test_a_non_sysop_cannot_name_another_player_even_if_they_try():
    with patch.object(hv, "is_sysop", return_value=False), patch.object(
        hv.io, "inputstring", return_value="zz_other"
    ):
        subject = hv.resolve_subject(MagicMock(), current="zz_me", requested="zz_other")
    assert subject == "zz_me"


def test_a_sysop_is_prompted_and_the_entered_moniker_is_read():
    with patch.object(hv, "is_sysop", return_value=True), patch.object(
        hv.io, "inputstring", return_value="zz_other"
    ) as prompt, patch.object(hv, "player_exists", return_value=True):
        subject = hv.resolve_subject(MagicMock(), current="zz_me")
    prompt.assert_called_once()
    assert subject == "zz_other"


def test_a_sysop_entering_nothing_gets_their_own_history():
    with patch.object(hv, "is_sysop", return_value=True), patch.object(
        hv.io, "inputstring", return_value=""
    ), patch.object(hv, "player_exists", return_value=True):
        subject = hv.resolve_subject(MagicMock(), current="zz_me")
    assert subject == "zz_me"


def test_an_unknown_moniker_is_refused_and_nothing_is_read():
    with patch.object(hv, "is_sysop", return_value=True), patch.object(
        hv.io, "inputstring", return_value="zz_nobody"
    ), patch.object(hv, "player_exists", return_value=False):
        subject = hv.resolve_subject(MagicMock(), current="zz_me")
    assert subject is None


def test_totals_are_the_sum_of_the_island_rows_per_turn():
    rows = [
        {"turnts": "t1", "subjectkey": "island-a", "births": 4, "natural_deaths": 2, "captured": 0, "colony": 0},
        {"turnts": "t1", "subjectkey": "island-b", "births": 6, "natural_deaths": 3, "captured": 5, "colony": 250},
        {"turnts": "t2", "subjectkey": "island-a", "births": 1, "natural_deaths": 1, "captured": 0, "colony": 0},
    ]
    totals = hv.totals_by_turn(rows)
    assert totals["t1"] == {"births": 10, "natural_deaths": 5, "captured": 5, "colony": 250}
    assert totals["t2"] == {"births": 1, "natural_deaths": 1, "captured": 0, "colony": 0}


def test_no_islands_gives_an_empty_history_not_an_error():
    assert hv.totals_by_turn([]) == {}


def test_history_is_newest_first():
    rows = [
        {"turnts": "2026-01-01", "subjectkey": "island-a", "births": 1, "natural_deaths": 0, "captured": 0, "colony": 0},
        {"turnts": "2026-03-01", "subjectkey": "island-a", "births": 2, "natural_deaths": 0, "captured": 0, "colony": 0},
    ]
    ordered = hv.order_newest_first(list(hv.totals_by_turn(rows)))
    assert ordered == ["2026-03-01", "2026-01-01"]


def test_a_long_history_is_paginated():
    turns = [f"2026-01-{i:02d}" for i in range(1, 26)]
    pages = hv.paginate(turns, size=10)
    assert len(pages) == 3
    assert pages[0] == turns[:10]
    assert pages[2] == turns[20:]
    assert sum(len(p) for p in pages) == 25
