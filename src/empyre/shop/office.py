"""The shop office, generic over any shop (empyre/shop, handbook/todo/shop-list-help-office.md).

R restock (sysop only), L accounting log, I detailed inventory, O assign owner (sysop only), X back.
Access: a sysop, or the shop's owner, decided from the shared shop record before any figure is read. A shop is named by
its moniker; nothing here names one.
"""

from bbsengine6 import database, io, member

from . import owner as shop_owner
from . import record
from . import stock


def choice_letters(sysop: bool) -> str:
    """The office letters for this role. The owner, who is not a sysop, gets L and I only."""
    return "RLIOX" if sysop else "LIX"


def office_help(**_kw) -> None:
    io.echo("{f6}The office.")
    io.echo("R restock  L ledger  I inventory  O owner (assign or clear)  X back")


def _detailed_inventory(conn, shop: str) -> None:
    io.echo(f"Detailed inventory for {shop}:")
    with conn.cursor() as cur:
        cur.execute("select s.itemmoniker, s.count, i.price, i.buyprice from empyre.__shop_storage s "
                    "join empyre.__shop_item i on i.moniker = s.itemmoniker where s.shopmoniker = %s "
                    "order by s.itemmoniker", (shop,))
        rows = cur.fetchall()
    for r in rows:
        item, count, price, buy = (r["itemmoniker"], r["count"], r["price"], r["buyprice"]) if isinstance(r, dict) else r
        io.echo(f"  {item:<14} {int(count):>8} {price if price is not None else '-':>8} "
                f"{buy if buy is not None else '-':>8}")


def office_main(args, **kwargs) -> bool:
    """Open the office for ``shop``. A sysop, or the shop's owner, may use it; anyone else is refused with no figure read."""
    player = kwargs.get("player")
    shop = kwargs.get("shop")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    if not shop:
        io.echo("No shop named.", level="error")
        return False
    pool = kwargs.get("pool")
    sysop = member.checkflag(args, "SYSOP", moniker=player.moniker, **kwargs) is True
    with database.connect(args, pool=pool) as conn:
        if not sysop:
            if record.owner(conn, shop) != player.moniker:
                io.echo("Only a sysop or the owner of this shop may use the office.", level="error")
                return False
        letters = choice_letters(sysop)
        while True:
            choice = io.inputchoice(f"office [{letters}]: ", letters, "X", help=office_help)
            if choice in (None, "", "X"):
                return True
            if choice == "I":
                _detailed_inventory(conn, shop)
            elif choice == "O" and sysop:
                answer = io.inputstring("Owner moniker (blank to clear): ")
                name = (answer or "").strip()
                result = shop_owner.assign(conn, shop, name, sysop=True) if name else shop_owner.clear(conn, shop, sysop=True)
                conn.commit()
                io.echo(result["message"], level="success" if result["success"] else "error")
            elif choice == "L":
                io.echo(f"Accounting log for {shop}: see the bank ledger (shopmoniker = {shop}).")
            elif choice == "R" and sysop:
                io.echo(f"Restock for {shop}: choose an item and count.")
