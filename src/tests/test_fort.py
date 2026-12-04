"""Forts: built on an island from timber, never carried on a ship.

Archive rules (mdl.emp.delx2.txt:50215-50221): 5 tons of timber per fort, and each fort adds 3 cannons.
Monikers are "<island moniker> #<n>", with n the next free number for that island.
"""

import pytest

from empyre.fort import lib as fortlib


class TestCost:
    def test_five_tons_of_timber_per_fort(self):
        assert fortlib.TIMBER_PER_FORT == 5

    def test_three_cannons_per_fort(self):
        assert fortlib.CANNONS_PER_FORT == 3

    def test_timber_needed_scales_with_count(self):
        assert fortlib.timber_needed(1) == 5
        assert fortlib.timber_needed(4) == 20

    def test_a_non_positive_count_needs_nothing(self):
        assert fortlib.timber_needed(0) == 0


class TestMoniker:
    def test_first_fort_on_an_island_is_number_one(self):
        assert fortlib.next_moniker("Spice Isle", []) == "Spice Isle #1"

    def test_next_number_follows_the_highest_existing(self):
        existing = ["Spice Isle #1", "Spice Isle #2", "Spice Isle #3"]
        assert fortlib.next_moniker("Spice Isle", existing) == "Spice Isle #4"

    def test_numbers_are_per_island(self):
        existing = ["Other Isle #7"]
        assert fortlib.next_moniker("Spice Isle", existing) == "Spice Isle #1"

    def test_a_gap_is_not_reused(self):
        existing = ["Spice Isle #1", "Spice Isle #3"]
        assert fortlib.next_moniker("Spice Isle", existing) == "Spice Isle #4"


class TestFortResources:
    def test_a_new_fort_has_three_cannons(self):
        assert fortlib.new_fort_resources() == {"cannons": {"value": 3}}


class TestAssemble:
    def test_assemble_spends_timber_and_adds_a_fort(self):
        island = {"moniker": "Spice Isle", "resources": {"timber": {"value": 12}}}
        created = []
        result = fortlib.assemble_on_island(island, count=2, existing=[], insert=created.append)
        assert result is True
        assert island["resources"]["timber"]["value"] == 2  # 12 - 2*5
        assert [f["moniker"] for f in created] == ["Spice Isle #1", "Spice Isle #2"]
        assert all(f["resources"] == {"cannons": {"value": 3}} for f in created)

    def test_assemble_refuses_when_timber_is_short(self):
        island = {"moniker": "Spice Isle", "resources": {"timber": {"value": 4}}}
        created = []
        result = fortlib.assemble_on_island(island, count=1, existing=[], insert=created.append)
        assert result is False
        assert island["resources"]["timber"]["value"] == 4  # nothing spent
        assert created == []

    def test_assemble_with_no_timber_key_is_refused(self):
        island = {"moniker": "Spice Isle", "resources": {}}
        created = []
        assert fortlib.assemble_on_island(island, count=1, existing=[], insert=created.append) is False
        assert created == []

    def test_assemble_rejects_a_non_positive_count(self):
        island = {"moniker": "Spice Isle", "resources": {"timber": {"value": 50}}}
        created = []
        assert fortlib.assemble_on_island(island, count=0, existing=[], insert=created.append) is False
        assert created == []


class TestTimberUnload:
    def test_unloading_timber_at_an_island_adds_it_to_the_island(self):
        island = {"moniker": "Spice Isle", "resources": {}}
        fortlib.add_island_resource(island, "timber", 9)
        assert island["resources"]["timber"]["value"] == 9

    def test_unloading_adds_to_existing_island_timber(self):
        island = {"moniker": "Spice Isle", "resources": {"timber": {"value": 3}}}
        fortlib.add_island_resource(island, "timber", 9)
        assert island["resources"]["timber"]["value"] == 12


class TestCannonsFromAFort:
    def test_loading_cannons_reduces_the_fort(self):
        fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 3}}}
        taken = fortlib.take_cannons(fort, 2)
        assert taken == 2
        assert fort["resources"]["cannons"]["value"] == 1

    def test_cannot_take_more_than_the_fort_holds(self):
        fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 1}}}
        with pytest.raises(ValueError):
            fortlib.take_cannons(fort, 2)
        assert fort["resources"]["cannons"]["value"] == 1

    def test_taking_a_non_positive_amount_is_refused(self):
        fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 3}}}
        with pytest.raises(ValueError):
            fortlib.take_cannons(fort, 0)
        assert fort["resources"]["cannons"]["value"] == 3
