from bbsengine6 import io, util
from . import lib as libisland


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    util.heading("island")
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    # The island menu acts on the island the selected ship is docked at (its location is island:<name>).
    ship = kwargs.get("ship")
    islandmoniker = libisland.island_for_ship_location(getattr(ship, "location", None))
    if islandmoniker is None:
        io.echo("Your ship is not docked at an island.", level="error")
        return False
    from .main import main as islandmenu

    return islandmenu(args, player=player, islandmoniker=islandmoniker, **kwargs)
