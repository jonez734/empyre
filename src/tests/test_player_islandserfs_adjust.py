"""adjust() loads islandserfs from empyre.__island.resources, through the island loader, when the player has a pool.

Without a pool there is no database to read, so adjust() leaves islandserfs alone. These tests call the real adjust().
The player is built through the real constructor with a stub connection, so no database is needed.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from empyre import player as libplayer


def _player(pool, moniker="p1", islandserfs=0):
    args = SimpleNamespace(debug=False)
    p = libplayer.Player(args, conn=MagicMock())
    p.moniker = moniker
    p.pool = pool
    p.islandserfs = islandserfs
    return p


def _adjust(p, load_return=None, load_side_effect=None):
    # The fort and ship counts are database reads like the island loader, so they are stubbed too (no DB here).
    with patch("empyre.island.lib.getresource", return_value=load_return) as load, patch(
        "empyre.fort.lib.count_for_player", return_value=0
    ), patch("empyre.ship.lib.retire_excess", return_value=0), patch(
        "empyre.ship.lib.count", return_value=0
    ):
        if load_side_effect is not None:
            load.side_effect = load_side_effect
        with patch.object(libplayer.io, "echo", lambda *a, **k: None), patch.object(
            libplayer, "calculaterank", return_value=0
        ):
            p.adjust()
    return load


def test_adjust_loads_island_serfs_through_the_loader_when_a_pool_is_present():
    p = _player(pool=object())
    load = _adjust(p, load_return=35)
    load.assert_called_once()
    assert load.call_args.args[1] == "p1"
    assert load.call_args.args[2] == "serfs"
    assert load.call_args.kwargs["pool"] is p.pool
    assert p.islandserfs == 35


def test_adjust_without_a_pool_does_not_query_the_database():
    p = _player(pool=None, islandserfs=12)
    load = _adjust(p, load_return=99)
    load.assert_not_called()
    assert p.islandserfs == 12


def test_points_count_the_loaded_island_serfs():
    p = _player(pool=object())
    _adjust(p, load_return=5000)
    # The island term is islandserfs / 1000 in the third group, so 5000 island serfs adds 5 points.
    assert p.islandserfs == 5000
    assert p.points == libplayer.calculatepoints(p)
