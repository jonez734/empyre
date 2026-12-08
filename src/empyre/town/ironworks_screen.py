"""The Iron Works (town key I): a menu_next menu of buy, sell and (sysop) restock options. See ironworks_menu.py."""

from bbsengine6 import io, member

from . import ironworks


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
    from . import ironworks_string_menu
    ironworks_string_menu.run_loop(args, player, sysop=sysop, owner=is_owner, pool=kwargs.get("pool"))
    return True
