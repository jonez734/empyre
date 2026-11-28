# @since 20220803 created 'drydock' module @see mdl.emp.delx2.txt#50277
# @since 20231222 renamed 'drydock' to 'dock'
# import bbsengine6 as bbsengine
from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from . import lib as libempyre
from .ship import lib as libship


def scanshiplocations(args, location):
    _sql = "select * from empyre.ship where ownerid=%s and location=%s"
    _dat = (location,)


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    subparser = kwargs.get("subparser")
    return None


def dockhelp(**kwargs):
    io.echo("{var:optioncolor}[T]{var:labelcolor} Trade")
    io.echo("{var:optioncolor}[S]{var:labelcolor} Ship :ship:")
    io.echo("{var:optioncolor}[R]{var:labelcolor} Recruit navigator")
    io.echo("{var:optioncolor}[X]{var:labelcolor} Exit{var:normalcolor} :door:")
    return True


def dock_menu_options(run, quit_action=None):
    """The dock menu as menu_next options. X is the exit, with Q as its alias.

    ``run(key, title)`` is called for T, S and R. The exit runs ``quit_action``.
    """
    return [
        MenuOption(letter="T", label="Trade", action=lambda _s: run("T", "Trade")),
        MenuOption(letter="S", label="Ship", action=lambda _s: run("S", "Ship")),
        MenuOption(
            letter="R",
            label="Recruit navigator",
            action=lambda _s: run("R", "Recruit navigator"),
        ),
        MenuOption(
            letter="X",
            label="Exit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        ),
    ]


def trade(args, **kwargs):
    player = kwargs.get("player", None)

    yrd = player.getresource("shipyards")
    libempyre.trade(args, player, "shipyards", **yrd)

    #    shp = player.getresource("ships")
    #    libempyre.trade(args, player, "ships", **shp)

    nav = player.getresource("navigators")
    libempyre.trade(args, player, "navigators", **nav)

    player.adjust()
    player.save()


def main(args, **kwargs):
    player = kwargs.get("player", None)
    if player is None:
        io.echo("you do not exist! go away!", level="error")
        return False

    libempyre.setbottombar(args, "dock", player=player)

    io.echo("checking ship count..: ", end="")
    s = libship.count(args, playermoniker=player.moniker, **kwargs)
    io.echo(f"{s=}")

    if player.ships != s:
        player.ships = s
        player.adjust()
        player.save()

    done = False
    while not done:
        util.heading("dock")
        dockhelp()
        shp = player.getresource("ships")
        nav = player.getresource("navigators")
        yrd = player.getresource("shipyards")
        io.echo(
            f"You have {util.pluralize(player.ships, **shp)}, {util.pluralize(player.shipyards, **yrd)}, and {util.pluralize(player.navigators, **nav)}"
        )
        def run(key, title):
            if key == "T":
                trade(args, **kwargs)
            elif key == "R":
                io.echo("Recuit Navigator{/all}")
                if player.ships == 0:
                    io.echo("You do not have any ships.")
                elif player.navigators <= player.ships and player.ships > 0:
                    need = abs(player.ships - player.navigators)
                    if need > 0:
                        #                    nav = player.getresource("navigators")
                        #                    shp = player.getresource("ships")
                        io.echo(
                            f"You need {util.pluralize(need, **nav)} to outfit your {util.pluralize(player.ships, **shp)}."
                        )
                        libempyre.trade(args, player, "navigators", "navigators", **nav)
            elif key == "S":
                io.echo("Ships{/all}")
                libempyre.runmodule(args, "ship", location="mainland", **kwargs)

        def quit_dock(_state=None):
            io.echo("exit")

        options = dock_menu_options(run, quit_action=quit_dock)
        # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter != "X")
        choice = read_menu(
            f"{{var:promptcolor}}dock [{{var:optioncolor}}(X){keys}{{var:promptcolor}}]: {{var:inputcolor}}",
            options,
            state=player,
            mode="key",
            default="X",
            help=dockhelp,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
            break

    return True
