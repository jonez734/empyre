import argparse

from bbsengine6 import database, io
from bbsengine6.menu_next import MenuOption, read_menu

from .. import lib as libempyre
from . import lib as libship


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return libship.buildargs(args, **kwargs)


def ship_menu_options(run, quit_action=None):
    """The ship menu as menu_next options. X is the exit, with Q as its alias.

    ``run(key, title)`` is called for L, U, S and M. The exit runs ``quit_action``.
    """
    return [
        MenuOption(letter="L", label="Load", action=lambda _s: run("L", "Load")),
        MenuOption(letter="U", label="Unload", action=lambda _s: run("U", "Unload")),
        MenuOption(letter="M", label="Moniker", action=lambda _s: run("M", "Moniker")),
        MenuOption(letter="S", label="Sail", action=lambda _s: run("S", "Sail")),
        MenuOption(letter="I", label="Go ashore", action=lambda _s: run("I", "Go ashore")),
        MenuOption(
            letter="X",
            label="Exit to dock",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        ),
    ]


def can_go_ashore(ship) -> bool:
    """A ship can go ashore only when it is docked at an island (location island:<name>)."""
    from ..island import lib as islandlib

    return islandlib.island_for_ship_location(getattr(ship, "location", None)) is not None


def rename(args: argparse.Namespace, ship, **kwargs) -> bool:
    """Ask for a new moniker and save it. Returns False when the name is unchanged (nothing saved)."""
    moniker = libship.inputshipname(
        args, "ship's moniker:", ship.moniker, noneok=True, **kwargs
    )
    if libship.is_blank_name(moniker):
        io.echo("aborted")
        return False
    if moniker == ship.moniker:
        io.echo("no change")
        return False
    if ship.save(moniker=moniker) is False:
        io.echo("unable to save ship's moniker", level="error")
        return False
    ship.adjust()
    return True


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    io.echo("ships")

    #    io.echo(f"empyre.ship.main.200: {kwargs.get('pool')=}", level="debug")

    def _work(conn):
        select_kwargs = dict(kwargs)
        select_kwargs["conn"] = conn
        ship = libship.selectship(args, **select_kwargs)
        if ship is None:
            return True

        module_kwargs = dict(kwargs)
        module_kwargs["conn"] = conn
        module_kwargs["ship"] = ship
        done = False
        while not done:
            player.adjust()
            ship.adjust()
            if libship.save_player_and_ship(args, player, ship, conn=conn) is False:
                return False
            io.echo("{optioncolor}[L]{labelcolor} Load")
            io.echo("{optioncolor}[U]{labelcolor} Unload")
            io.echo(f"{{optioncolor}}[M]{{labelcolor}} Moniker: {ship.moniker}")
            io.echo("{optioncolor}[S]{labelcolor} Sail")
            io.echo("{optioncolor}[X]{labelcolor} Exit to dock")

            libempyre.setbottombar(args, f"ship: {ship.moniker}", player=player)

            def run(key, title):
                if key == "M":
                    rename(args, ship, **kwargs)
                elif key == "L":
                    libship.runmodule(args, "load", **module_kwargs)
                elif key == "U":
                    libship.runmodule(args, "unload", **module_kwargs)
                elif key == "S":
                    libship.runmodule(args, "sail", **module_kwargs)
                elif key == "I":
                    if can_go_ashore(ship):
                        libempyre.runmodule(args, "island", **module_kwargs)
                    else:
                        io.echo("Your ship is not docked at an island.", level="error")

            def quit_ship(_state=None):
                io.echo("Exit")

            options = ship_menu_options(run, quit_action=quit_ship)
            choice = read_menu(
                "{promptcolor}Choose a ship action: {inputcolor}",
                options,
                state=player,
                mode="listbox",
                default="X",
                listbox_args=args,
                listbox_title=f"Ship: {ship.moniker}",
                drawshadow=True,
            )
            if choice.key == "X":
                done = True
        return True

    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    shipcount = libship.count(args, player.moniker, **kwargs)
    if libship.excess_ships(shipcount, player.shipyards) > 0:
        shipyardres = player.getresource("shipyards")
        libempyre.trade(args, player, "shipyards", **shipyardres)
        shipcount = libship.count(args, player.moniker, **kwargs)
        if libship.excess_ships(shipcount, player.shipyards) > 0:
            io.echo("aborted")
            return False

    player.adjust()
    player.save()

    conn = kwargs.get("conn", None)
    if conn is None:
        pool = kwargs.get("pool", None)
        with database.connect(args, pool=pool) as conn:
            return _work(conn)
    return _work(conn)
