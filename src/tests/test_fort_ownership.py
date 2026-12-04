"""A fort belongs to the player who owns its island. Cannon transfers require that ownership; an unclaimed fort can be
claimed by a player docked at its island, after saying yes.
"""

import argparse

import pytest

from empyre.fort import lib as fortlib


def test_the_owner_of_the_fort_is_the_owner_of_its_island(monkeypatch):
    monkeypatch.setattr(fortlib, "_island_owner", lambda args, islandmoniker, **kw: "p1")
    assert fortlib.fort_owner(argparse.Namespace(), "Spice Isle", pool=None) == "p1"


def test_an_unclaimed_island_has_no_owner(monkeypatch):
    monkeypatch.setattr(fortlib, "_island_owner", lambda args, islandmoniker, **kw: None)
    assert fortlib.fort_owner(argparse.Namespace(), "Spice Isle", pool=None) is None


def test_a_transfer_by_a_non_owner_is_refused_and_writes_nothing(monkeypatch):
    written = []
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda *a, **k: True)
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "someone_else")
    monkeypatch.setattr(fortlib, "_write_transfer", lambda *a, **k: written.append(1))
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 2}}}
    with pytest.raises(PermissionError):
        fortlib.transfer_remove(argparse.Namespace(), "s1", "Spice Isle", fort, {"cannons": {"value": 0}}, 1, playermoniker="p1", pool=None)
    assert written == []


def test_the_owner_can_transfer(monkeypatch):
    written = []
    monkeypatch.setattr(fortlib, "_fort_on_island", lambda *a, **k: True)
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "p1")
    monkeypatch.setattr(fortlib, "_write_transfer", lambda *a, **k: written.append(1))
    fort = {"moniker": "Spice Isle #1", "resources": {"cannons": {"value": 2}}}
    assert fortlib.transfer_remove(argparse.Namespace(), "s1", "Spice Isle", fort, {"cannons": {"value": 0}}, 1, playermoniker="p1", pool=None) == 1
    assert written == [1]


def test_an_unclaimed_fort_can_be_claimed_by_a_docked_player(monkeypatch):
    claimed = []
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: None)
    monkeypatch.setattr(fortlib, "_claim_island", lambda args, islandmoniker, playermoniker, **kw: claimed.append((islandmoniker, playermoniker)) or True)
    assert fortlib.claim_unclaimed(argparse.Namespace(), "Spice Isle", "p1", pool=None) is True
    assert claimed == [("Spice Isle", "p1")]


def test_claiming_a_fort_that_already_has_an_owner_is_refused(monkeypatch):
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "p2")
    monkeypatch.setattr(fortlib, "_claim_island", lambda *a, **k: pytest.fail("must not claim"))
    assert fortlib.claim_unclaimed(argparse.Namespace(), "Spice Isle", "p1", pool=None) is False


def test_an_unclaimed_island_asks_before_claiming(monkeypatch):
    from empyre.island import main as islandmain_mod
    import importlib

    islandmain = importlib.import_module("empyre.island.main")
    asked = []
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: None)
    monkeypatch.setattr(fortlib, "claim_unclaimed", lambda *a, **k: asked.append("claimed") or True)
    monkeypatch.setattr(islandmain.io, "inputboolean", lambda *a, **k: asked.append("asked") or True)
    assert islandmain._ensure_owner(argparse.Namespace(), "Spice Isle", "p1", pool=None) is True
    assert asked == ["asked", "claimed"]


def test_declining_the_claim_changes_nothing(monkeypatch):
    from empyre.island import main as islandmain_mod
    import importlib

    islandmain = importlib.import_module("empyre.island.main")
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: None)
    monkeypatch.setattr(fortlib, "claim_unclaimed", lambda *a, **k: pytest.fail("must not claim"))
    monkeypatch.setattr(islandmain.io, "inputboolean", lambda *a, **k: False)
    assert islandmain._ensure_owner(argparse.Namespace(), "Spice Isle", "p1", pool=None) is False


def test_another_players_island_is_refused_without_asking(monkeypatch):
    import importlib

    islandmain = importlib.import_module("empyre.island.main")
    monkeypatch.setattr(fortlib, "fort_owner", lambda *a, **k: "p2")
    monkeypatch.setattr(islandmain.io, "inputboolean", lambda *a, **k: pytest.fail("must not ask"))
    assert islandmain._ensure_owner(argparse.Namespace(), "Spice Isle", "p1", pool=None) is False
