"""Unload: check the resource is on the manifest before reading it, and clamp a negative entry before comparing.

Regressions: reading manifestentry['value'] before the not-on-board check raised TypeError; comparing amount against a
negative manifest entry let the availability message show a negative count.
"""

import argparse
import importlib
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

unload_mod = importlib.import_module("empyre.ship.unload")


def _player(grain=1):
    p = MagicMock()
    p.grain = grain
    p.save = MagicMock()
    p.adjust = MagicMock()
    p.getresource.return_value = {"singular": "bushel", "plural": "bushels", "emoji": ""}
    return p


def _ship(manifest):
    s = MagicMock()
    s.manifest = manifest
    s.adjust = MagicMock()
    s.save = MagicMock()
    return s


def _run(player, ship, amount=1):
    echoes = []
    op = SimpleNamespace(status="ok", item=SimpleNamespace(pk="grain"))
    with patch.object(unload_mod.manifest, "select_item", return_value=op), \
         patch.object(unload_mod.io, "inputinteger", return_value=amount), \
         patch.object(unload_mod.io, "echo", lambda *a, **k: echoes.append(str(a[0]) if a else "")), \
         patch.object(unload_mod.database, "commit"):
        result = unload_mod.main(argparse.Namespace(debug=False), player=player, ship=ship)
    return result, echoes


def test_an_absent_resource_is_reported_not_crashed_on():
    player = _player()
    ship = _ship({})
    result, echoes = _run(player, ship)
    assert result is True
    assert any("do not have any grain on board" in e for e in echoes)


def test_an_absent_resource_is_not_added_to_the_manifest():
    """Choosing an absent resource must not create a manifest entry as a side effect."""
    player = _player()
    ship = _ship({})
    _run(player, ship)
    assert "grain" not in ship.manifest


def test_a_negative_manifest_entry_is_clamped_before_the_availability_check():
    """A negative count on the manifest must not be shown as the amount the ship has."""
    player = _player()
    ship = _ship({"grain": {"value": -3}})
    _, echoes = _run(player, ship, amount=2)
    assert not any("-3" in e for e in echoes), "a negative count must never be displayed"
    assert any("This ship has" in e for e in echoes), "the refusal still reports what the ship holds (none)"
