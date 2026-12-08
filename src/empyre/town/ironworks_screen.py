"""The Iron Works (town key I): a menu_next menu of buy, sell and (sysop) restock options. See ironworks_menu.py."""

from bbsengine6 import io, member
from bbsengine6.menu_next import read_menu

from . import ironworks
from . import ironworks_menu


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    sysop = member.checkflag(args, "SYSOP", **kwargs) is True
    # The owner sees the info screen (V) too; the owner is read once, before the menu is built.
    from . import ironworks_info
    owner = ironworks_info.read_owner(args, pool=kwargs.get("pool"))
    is_owner = owner is not None and owner == player.moniker
    done = False

    def run(key):
        ironworks_menu.run_option(args, player, key, **kwargs)

    def quit_shop(_state=None):
        nonlocal done
        done = True

    def show_help(**_kw):
        io.echo("{f6}Welcome to the Iron Works.")
        io.echo(f"Cannons: buy {ironworks.cannon_price()}, the shop pays {ironworks.buy_price('cannons')}.")
        io.echo(f"Cannonballs: buy {ironworks.ball_price()}, the shop pays {ironworks.buy_price('cannonballs')}.")

    while not done:
        options = ironworks_menu.ironworks_options(run, sysop=sysop, owner=is_owner, quit_action=quit_shop)
        keys = "".join(o.letter for o in options if o.letter != "X")
        read_menu(
            f"{{promptcolor}}iron works [{{optioncolor}}(X){keys}{{promptcolor}}]: {{inputcolor}}",
            options,
            state=player,
            mode="key",
            default="X",
            help=show_help,
            reader=io.inputchoice,
        )
    return True
