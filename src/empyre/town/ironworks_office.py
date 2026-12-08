"""The Iron Works office: a submenu of the shop, for a sysop or the owner (handbook/todo/shop-list-help-office.md).

R restock (sysop only), L accounting log (sysop and owner), I detailed inventory (sysop and owner), X back to the shop.
Access is decided before any figure is read: a player who is neither a sysop nor the owner is refused with no read.
"""

from bbsengine6 import database, io, member

from . import ironworks_info
from . import cannonball_db
from .cannonball_db import clear_owner, set_owner


def choice_letters(sysop: bool, owner: bool) -> str:
    """The office letters for this role. R is sysop only; L and I are for a sysop or the owner; X goes back."""
    letters = "LI"
    if sysop:
        letters = "RLIO"
    return letters + "X"


def detailed_inventory(args, pool=None) -> None:
    """I: the stock with sell and buy-back prices, the buy ratio, and the shop's coin balance. Sysop and owner only."""
    rows = ironworks_info.read_inventory(args, pool=pool)
    io.echo("Detailed inventory:")
    io.echo(f"  {'item':<14} {'count':>8} {'sell':>8} {'buy':>8} {'ratio':>7}")
    for r in rows:
        price, buy = r.get("price"), r.get("buyprice")
        ratio = "-" if not price else f"{(buy or 0) / price:.2f}"
        io.echo(f"  {r['itemmoniker']:<14} {int(r['count']):>8} {ironworks_info._money(price)} "
                f"{ironworks_info._money(buy)} {ratio:>7}")
    io.echo(f"Shop coins: {ironworks_info.shop_coins(args, pool=pool)}")


def assign_owner(args, pool=None) -> None:
    """O: a sysop names the owner of the Iron Works, or leaves the answer blank to clear the owner.

    The name is tab-completed over the player records. set_owner checks the player exists and writes the one shop row.
    """
    from bbsengine6.io.completemoniker import completemoniker
    # The lookup connection serves completion only, and is closed when the prompt returns (as the player prompt does).
    with database.connect(args, pool=pool) as lookup:
        answer = io.inputstring("Owner moniker (blank to clear): ",
                                completer=completemoniker(lookup, "empyre.player", ["moniker"]))
    name = (answer or "").strip()
    if not name:
        result = clear_owner(args, sysop=True, pool=pool)
    else:
        result = set_owner(args, name, sysop=True, pool=pool)
    io.echo(result["message"], level="success" if result["success"] else "error")


def office_help(**_kw) -> None:
    """The office's help: every key it offers, so the O here (owner) is explained beside the shop's O (office)."""
    io.echo("{f6}The office.")
    io.echo("R restock  L ledger  I inventory  O owner (assign or clear)  X back")


def office_main(args, **kwargs) -> bool:
    """Open the office for a sysop or the owner. Anyone else is refused before any figure is read."""
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    pool = kwargs.get("pool")
    sysop = member.checkflag(args, "SYSOP", moniker=player.moniker, **kwargs) is True
    if sysop:
        owner = ironworks_info.read_owner(args, pool=pool)
    else:
        owner = ironworks_info.read_owner(args, pool=pool)
        if owner is None or owner != player.moniker:
            io.echo("Only a sysop or the owner of the Iron Works may use the office.", level="error")
            return False
    letters = choice_letters(sysop=sysop, owner=True)
    while True:
        choice = io.inputchoice(f"office [{letters}]: ", letters, "X", help=office_help)
        if choice in (None, "", "X"):
            return True
        if choice == "R" and sysop:
            from . import ironworks_string_menu
            ironworks_string_menu._restock(args, pool)
        elif choice == "L":
            for line in ironworks_info.render_ledger(ironworks_info.read_ledger(args)):
                io.echo(line)
        elif choice == "I":
            detailed_inventory(args, pool=pool)
        elif choice == "O" and sysop:
            assign_owner(args, pool=pool)
