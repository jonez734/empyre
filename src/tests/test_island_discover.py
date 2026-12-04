"""Island discovery and the island-serfs loader.

- A sighting is a 1-in-6 roll, and needs at least one ship at sea (archive mdl.emp.delx2.txt:50500-50502).
- Claiming costs 1000 to 1200 coins (1000 plus a 0-200 roll).
- A claimed island starts with 10 serfs.
- getresource(args, moniker, "serfs") sums the serfs over every island a player owns, and counts 0 for missing keys or
  no islands.

These tests use stubs for the bank and the database, so they need no running server.
"""

import argparse
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from empyre.island import discover
from empyre.island import lib as island_lib


def _args():
    return argparse.Namespace(debug=False)


class TestSighting:
    def test_needs_a_ship_at_sea(self):
        with patch.object(discover, "die", return_value=1):
            assert discover.sighting(ships_at_sea=0) is False

    def test_a_one_on_a_d6_sights_an_island(self):
        # The archive's 1-in-6 sighting (usr(30)+1 > 5 is the no-sighting branch), modelled as one face of a d6.
        with patch.object(discover, "die", return_value=1):
            assert discover.sighting(ships_at_sea=1) is True

    def test_any_other_face_sights_nothing(self):
        for face in range(2, 7):
            with patch.object(discover, "die", return_value=face):
                assert discover.sighting(ships_at_sea=1) is False

    def test_the_roll_is_a_d6(self):
        seen = []

        def fake_die(sides):
            seen.append(sides)
            return 1

        with patch.object(discover, "die", side_effect=fake_die):
            discover.sighting(ships_at_sea=1)
        assert seen == [6]


class TestClaimCost:
    def test_cost_is_between_1000_and_1200(self):
        for roll in (0, 1, 100, 200):
            with patch.object(discover, "fraction", return_value=roll):
                assert discover.claim_cost() == 1000 + roll

    def test_cost_range_bounds(self):
        assert discover.claim_cost() >= 1000
        assert discover.claim_cost() <= 1200


class TestClaimedIslandSeed:
    def test_a_new_island_starts_with_10_serfs(self):
        seed = discover.new_island_resources()
        assert seed == {"serfs": {"value": 10}}


class TestResourceSum:
    def test_no_islands_is_zero(self):
        assert island_lib.sum_resource([], "serfs") == 0

    def test_sums_serfs_across_owned_islands(self):
        rows = [
            {"resources": {"serfs": {"value": 10}}},
            {"resources": {"serfs": {"value": 25}}},
        ]
        assert island_lib.sum_resource(rows, "serfs") == 35

    def test_missing_key_counts_zero(self):
        rows = [
            {"resources": {"horses": {"value": 4}}},
            {"resources": {"serfs": {"value": 7}}},
        ]
        assert island_lib.sum_resource(rows, "serfs") == 7

    def test_missing_resources_counts_zero(self):
        rows = [{"resources": None}, {"resources": {"serfs": {"value": 3}}}]
        assert island_lib.sum_resource(rows, "serfs") == 3

    def test_entry_with_no_value_counts_zero(self):
        rows = [{"resources": {"serfs": {}}}]
        assert island_lib.sum_resource(rows, "serfs") == 0

    def test_sums_any_named_resource(self):
        rows = [
            {"resources": {"horses": {"value": 4}}},
            {"resources": {"horses": {"value": 6}}},
        ]
        assert island_lib.sum_resource(rows, "horses") == 10
