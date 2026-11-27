"""libplayer.select chooses by how many players the member has.

0 players: a "new player!" heading and a moniker prompt, then the new player is created and returned.
1 player: that player is returned directly, with no listbox.
more than 1: the listbox of monikers, as before.

Written before the change: select() opens the listbox for every count today.
"""

import argparse
from unittest.mock import MagicMock, patch

import pytest

from empyre import player as libplayer


def _args():
    return argparse.Namespace(debug=False, databasename="zoid6test")


def _pool():
    return MagicMock(name="pool")


def test_zero_players_creates_a_new_player_and_returns_it():
    new = MagicMock(name="newplayer")
    with patch.object(libplayer, "count", return_value=0), \
            patch.object(libplayer, "new_player", return_value=new) as newp, \
            patch.object(libplayer, "_listbox") as listbox:
        got = libplayer.select(_args(), membermoniker="alice", pool=_pool())
    assert got is new
    newp.assert_called_once()
    listbox.assert_not_called()


def test_one_player_is_returned_directly_with_no_listbox():
    only = MagicMock(name="only")
    with patch.object(libplayer, "count", return_value=1), \
            patch.object(libplayer, "_only_player", return_value=only), \
            patch.object(libplayer, "_listbox") as listbox:
        got = libplayer.select(_args(), membermoniker="alice", pool=_pool())
    assert got is only
    listbox.assert_not_called()


def test_more_than_one_player_shows_the_listbox():
    chosen = MagicMock(name="chosen")
    with patch.object(libplayer, "count", return_value=2), \
            patch.object(libplayer, "_listbox", return_value=chosen) as listbox:
        got = libplayer.select(_args(), membermoniker="alice", pool=_pool())
    assert got is chosen
    listbox.assert_called_once()
