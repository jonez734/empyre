"""One sign-in and player load for the main menu and for subcommands.

open_session() signs the member in through bed. load_player() selects the member's player for the run. The main menu
and run_game() both call these, so 'empyre town' and 'empyre quests' get the same player and pool the menu does.
"""

from bbsengine6 import io

from . import auth
from . import player as libplayer


def open_session(args, pool):
    """Sign in through bed. Returns the moniker, or None after printing why sign-in failed.

    The pool is the caller's; it is passed for symmetry with load_player and is not used for the sign-in itself.
    """
    moniker = auth.authenticate(args)
    if moniker is None:
        io.echo("empyre: sign-in refused or bed unavailable", level="error")
        return None
    return moniker


def load_player(args, pool, moniker):
    """The member's player for this run, chosen the same way the main menu chooses it."""
    return libplayer.select(args, membermoniker=moniker, pool=pool)
