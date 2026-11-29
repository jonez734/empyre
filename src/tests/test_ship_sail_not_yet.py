"""Sail is not implemented yet. It must say so and report failure, not report success while doing nothing.

The owner chose to keep sail as a stub until the rules are decided: it tells the player sailing is not available, and
returns False so callers do not report that the ship set sail.
"""

import argparse
import importlib
from unittest.mock import MagicMock, patch

sail = importlib.import_module("empyre.ship.sail")


def test_sail_says_it_is_not_available_yet():
    out = []
    with patch.object(sail.io, "echo", lambda *a, **k: out.append(str(a[0]) if a else "")):
        sail.main(argparse.Namespace(debug=False), player=MagicMock(), ship=MagicMock())
    assert any("not available yet" in e for e in out)


def test_sail_returns_false_so_no_success_is_reported():
    with patch.object(sail.io, "echo", lambda *a, **k: None):
        result = sail.main(argparse.Namespace(debug=False), player=MagicMock(), ship=MagicMock())
    assert result is False


def test_sail_still_refuses_a_missing_player_or_ship():
    with patch.object(sail.io, "echo", lambda *a, **k: None):
        assert sail.main(argparse.Namespace(debug=False), player=None, ship=MagicMock()) is False
        assert sail.main(argparse.Namespace(debug=False), player=MagicMock(), ship=None) is False
