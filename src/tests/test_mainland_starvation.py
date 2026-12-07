"""Mainland starvation from underfeeding (archive mdl.emp.delx1.txt:51040-51045; handbook/todo/island-mainland-starvation.md).

Archive: pr = serfs*5 (the need), mh = bushels given to serfs, x = mh/pr.
If x < 1:  starved = int((pr - mh)/5) - int(rnd(1)*(pr - mh)/5 + 30), floored at 0.
"""

import importlib
from unittest.mock import patch

census = importlib.import_module("empyre.census")


def test_the_serf_need_is_five_bushels_per_serf():
    assert census.serf_need(serfs=1000) == 5000


def test_enough_grain_starves_nobody():
    with patch.object(census, "fraction_of_one", return_value=0.0):
        assert census.mainland_starved(serfs=1000, given=5000) == 0


def test_more_than_the_need_starves_nobody():
    with patch.object(census, "fraction_of_one", return_value=0.0):
        assert census.mainland_starved(serfs=1000, given=9000) == 0


def test_short_grain_starves_by_the_archive_formula():
    # need 5000, given 4000: pr-mh = 1000; int(1000/5)=200; rnd draw 0.5 -> int(0.5*1000/5 + 30) = int(130.0) = 130
    with patch.object(census, "fraction_of_one", return_value=0.5):
        assert census.mainland_starved(serfs=1000, given=4000) == 200 - 130


def test_starvation_is_floored_at_zero():
    # a tiny shortfall: int(4/5)=0, and the random term is at least 30, so the result is negative and must floor at 0
    with patch.object(census, "fraction_of_one", return_value=0.0):
        assert census.mainland_starved(serfs=1000, given=4999) == 0


def test_no_grain_at_all_starves_by_the_formula():
    # need 5000, given 0: int(5000/5)=1000; rnd 0.0 -> int(0 + 30)=30; starved = 970
    with patch.object(census, "fraction_of_one", return_value=0.0):
        assert census.mainland_starved(serfs=1000, given=0) == 970


def test_mainland_net_includes_starvation():
    # archive z(6) = z(3) + z(5) - j - z(1)
    with patch.object(census, "fraction_of_one", return_value=0.0):
        net = census.mainland_net(serfs=1000, given=0)
    births, immigration, starved, deaths = net["births"], net["immigration"], net["starved"], net["deaths"]
    assert net["net"] == births + immigration - starved - deaths


def test_mainland_end_serfs_is_start_plus_net_and_never_negative():
    with patch.object(census, "fraction_of_one", return_value=0.0):
        net = census.mainland_net(serfs=1000, given=0)
    assert net["end"] == 1000 + net["net"]
    assert net["end"] >= 0


def test_mainland_end_serfs_never_goes_below_zero():
    with patch.object(census, "fraction_of_one", return_value=0.0):
        net = census.mainland_net(serfs=10, given=0)
    assert net["end"] >= 0
