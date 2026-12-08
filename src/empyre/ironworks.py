"""`empyre ironworks`: run the Iron Works directly, as `town`, `dock` and `ship` run (a subcommand; not a default
module). The shop itself is town/ironworks_screen.py (menu_next); this module sets the bottom bar and runs it."""

from bbsengine6 import io

from . import lib as libempyre
from .town import ironworks_screen


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    """The subcommand takes no arguments of its own; the shared empyre options apply."""
    return None


def main(args, **kwargs):
    player = kwargs.get("player", None)
    if player is None:
        io.echo("you do not exist! go away!", level="error")
        return False
    libempyre.setbottombar(args, "ironworks", player=player)
    return ironworks_screen.main(args, **kwargs)
