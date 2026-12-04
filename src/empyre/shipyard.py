from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu
from .ship import lib as libship
from .player import SHIP_DISPLAY


def shipyard_menu_options(run, quit_action=None):
    """The shipyard menu as menu_next options. X is the exit, with Q as its alias.

    ``run(key, title)`` is called for B (build). The exit runs ``quit_action``.
    """
    return [
        MenuOption(letter="B", label="Build ship", action=lambda _s: run("B", "Build Ship")),
        MenuOption(
            letter="X",
            label="Quit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        ),
    ]


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    subparser = kwargs.get("subparser")
    return None


def help(**kwargs):
    io.echo(
        ":compass: {optioncolor}[R]{labelcolor}ecruit navigator{normalcolor}"
    )  # show how many are needed per ship
    io.echo(":package: {optioncolor}[E]{labelcolor}xports{normalcolor}")
    ##    io.echo(":anchor: {optioncolor}[S]{labelcolor}hips{normalcolor}")
    ##    io.echo(" {optioncolor}[T]{labelcolor}rade Shipyards{normalcolor}")
    io.echo("{f6}:door: {optioncolor}[Q]{labelcolor}uit{normalcolor}")
    return True


def main(args, **kwargs):
    currentplayer = kwargs.get("player", None)
    if currentplayer is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    if currentplayer.shipyards > 0:
        if (
            io.inputboolean(
                f"{{promptcolor}}visit shipyard? {{optioncolor}}[yN]{{promptcolor}}: {{inputcolor}}",
                "N",
                **kwargs,
            )
            is False
        ):
            io.echo("no shipyard visit")
            return True

    util.heading("shipyard")
    done = False

    def build():
        io.echo(f"Build Ship")
        coinres = currentplayer.getresource("coins")

        shipres = dict(SHIP_DISPLAY)

        if not libship.can_build_ship(
            libship.count(args, currentplayer.moniker, **kwargs), currentplayer.shipyards
        ):
            io.echo(
                f"you do not have enough shipyard capacity to build another ship"
            )
            return

        io.echo(
            f"A ship costs {util.pluralize(shipres['price'], **coinres)}. You have {util.pluralize(currentplayer.coins, **coinres)}"
        )

    # B leaves the menu after one build attempt, whether or not capacity allowed it (as the loop always did).
    def run(key, title):
        if key == "B":
            build()
            return True
        return None

    def quit_shipyard(_state=None):
        return None

    while not done:
        help()
        options = shipyard_menu_options(run, quit_action=quit_shipyard)
        # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter != "X")
        choice = read_menu(
            f"shipyard [{{inputcolor}}(X){keys}]: {{inputcolor}}",
            options,
            state=currentplayer,
            mode="key",
            default="X",
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
        elif choice.key == "B":
            done = True
    #        elif ch == "T":
    #            io.echo("Trade Shipyards")
    #            res = player.getresource("shipyards")
    #            lib.trade(args, player, **res)
    #        elif ch == "S":
    #            shipslistbox(args, player)
    return True
