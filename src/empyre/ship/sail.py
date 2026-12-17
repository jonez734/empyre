"""Sail: move a ship between ports and seas (handbook/todo/sail-and-discovery.md).

Ports are `mainland` and any island row, stored as `island:<name>`. Seas are the named sea locations, so a ship at sea
sits on the grid between ports. A ship at a sea has status `sailing`; at a port it is `docked`. A ship needs a navigator
to sail.
"""

import argparse

from bbsengine6 import io, util

# Named seas. A ship at sea sits at one of these; quests and the voyage roll fire here.
SEAS = ("sea:north", "sea:south", "sea:east")

PORT_STATUS = "docked"
SEA_STATUS = "sailing"


def init(args, **kwargs: dict) -> bool:
    return True


def access(args, op: str, **kwargs: dict) -> bool:
    return True


def buildargs(args: argparse.Namespace, **kwargs: dict) -> argparse.ArgumentParser | None:
    return None


def is_sea(location) -> bool:
    return location in SEAS


def is_port(location) -> bool:
    """A port is mainland or an island. Islands are stored as ``island:<name>``."""
    if location == "mainland":
        return True
    return isinstance(location, str) and location.startswith("island:")


def move(ship, destination) -> bool:
    """Move ``ship`` to ``destination`` if the voyage is allowed. Returns True when the ship moved.

    Allowed: port to sea, and sea to port. Refused: port to port, sea to sea, an unknown destination, and any ship
    without a navigator. A refused move leaves the ship unchanged.
    """
    if not getattr(ship, "navigator", False):
        return False
    here = ship.location
    allowed = (is_port(here) and is_sea(destination)) or (is_sea(here) and is_port(destination))
    if not allowed:
        return False
    ship.location = destination
    ship.status = SEA_STATUS if is_sea(destination) else PORT_STATUS
    return True


def destinations(ship, island_names=()) -> list:
    """The places this ship can sail to from where it is now.

    From a port: the three seas. From a sea: mainland, then every island in ``island_names``.
    """
    if is_port(ship.location):
        return list(SEAS)
    return ["mainland"] + [f"island:{name}" for name in island_names]


def choose_destination(args, ship, island_names=(), **kwargs):
    """Ask the player where to sail. Returns the chosen location, or None to cancel."""
    options = destinations(ship, island_names)
    if not options:
        return None
    io.echo("Sail to:")
    for n, dest in enumerate(options, start=1):
        io.echo(f"  {n}. {dest}")
    raw = io.inputstring("{promptcolor}destination (blank cancels): {inputcolor}", "", **kwargs)
    if raw is None or str(raw).strip() == "":
        return None
    try:
        idx = int(str(raw).strip())
    except ValueError:
        return None
    if 1 <= idx <= len(options):
        return options[idx - 1]
    return None


def owned_island_names(args, playermoniker, **kwargs) -> list:
    """Monikers of the islands this player owns, from empyre.__island. Empty when there are none or no database."""
    pool = kwargs.get("pool")
    if pool is None:
        return []
    from ..island import lib as islandlib

    return islandlib.island_monikers_for(args, playermoniker, pool=pool)


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist. Go Away!", level="error")
        return False
    ship = kwargs["ship"] if "ship" in kwargs else None
    if ship is None:
        io.echo("Your ship does not exist. Go Away!", level="error")
        return False

    util.heading("set sail")
    if not getattr(ship, "navigator", False):
        io.echo("This ship has no navigator, so it cannot sail.", level="error")
        return False

    rest = {k: v for k, v in kwargs.items() if k != "ship"}
    islands = owned_island_names(args, player.moniker, **rest)
    destination = choose_destination(args, ship, island_names=islands, **rest)
    if destination is None:
        return False

    if not move(ship, destination):
        io.echo(f"The ship cannot sail from {ship.location} to {destination}.", level="error")
        return False

    io.echo(f"Set sail for {destination}.", level="success")
    if is_sea(ship.location):
        on_sea_arrival(args, ship, **{k: v for k, v in kwargs.items() if k != "ship"})
    return True


def on_sea_arrival(args, ship, **kwargs):
    """Run what fires when a ship reaches a sea: the Island of Spice quest, then island discovery."""
    from empyre.island import discover
    from empyre.quests.islandofspice import main as islandofspice

    islandofspice.main(args, **kwargs)
    player = kwargs.get("player")
    if player is not None:
        from empyre.ship import lib as shiplib

        others = shiplib.sailing_count(args, player.moniker, exclude=ship.moniker, **kwargs)
        discover.on_arrival(
            player,
            ships_at_sea=shiplib.fleet_at_sea(others),
            sea=ship.location,
            args=args,
            **kwargs,
        )
