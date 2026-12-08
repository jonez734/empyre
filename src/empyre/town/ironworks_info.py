"""The Iron Works info screen: current inventory and the shop's accounting log.

Shown to a sysop and to the shop's owner only. Access is decided first (may_view); no figure is read for anyone refused.
The inventory is empyre.__shop_storage for the ironworks shop. The accounting log is the ironworks_bank ledger
(bank.__transaction), read through bank.Transaction.get_history.
"""

from bbsengine6 import bank, database, io, member

SHOP = "ironworks"
SHOP_ACCOUNT = "ironworks_bank"
PAGE_SIZE = 10


def may_view(args, moniker: str, owner, **kwargs) -> bool:
    """A sysop, or the shop's owner, may view the info screen. Everyone else is refused."""
    if member.checkflag(args, "SYSOP", moniker=moniker, **kwargs) is True:
        return True
    return owner is not None and owner == moniker


def read_owner(args, pool=None):
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute("select ownermoniker from empyre.__shop where moniker = %s", (SHOP,))
            row = cur.fetchone()
    return None if row is None else row["ownermoniker"]


def read_inventory(args, pool=None) -> list:
    with database.connect(args, pool=pool) as conn:
        with database.cursor(conn) as cur:
            cur.execute(
                "select s.itemmoniker, s.count, i.price, i.buyprice "
                "from empyre.__shop_storage s join empyre.__shop_item i on i.moniker = s.itemmoniker "
                "where s.shopmoniker = %s order by s.itemmoniker",
                (SHOP,),
            )
            return cur.fetchall()


def shop_coins(args, pool=None):
    """The shop's coin balance: the ironworks_bank account."""
    from bbsengine6 import bank
    return bank.BankService(args).get_balance(SHOP_ACCOUNT)


def read_ledger(args, limit: int = 50) -> list:
    return bank.Transaction(args).get_history(SHOP_ACCOUNT, limit=limit) or []


def _money(value) -> str:
    return "-" if value is None else f"{int(value):>8}"


def render_inventory(rows: list) -> list:
    """Each item with its count, its sale price (what a player pays), and its buy-back price (what the shop pays)."""
    lines = ["Inventory:", f"  {'item':<14} {'count':>8} {'sell':>8} {'buy':>8}"]
    for r in rows:
        lines.append(f"  {r['itemmoniker']:<14} {int(r['count']):>8} {_money(r.get('price'))} {_money(r.get('buyprice'))}")
    if not rows:
        lines.append("  (no stock rows)")
    return lines


def render_list(rows: list) -> list:
    """The shop's L list for any player: item, the price the player pays, then the count left in stock.
    Buy-back prices, the owner, and the accounting log are not shown here."""
    lines = ["Stock:", f"  {'item':<14} {'price':>8} {'left':>8}"]
    for r in rows:
        lines.append(f"  {r['itemmoniker']:<14} {_money(r.get('price'))} {int(r['count']):>8}")
    if not rows:
        lines.append("  (nothing in stock)")
    return lines


def list_main(args, **kwargs) -> bool:
    """L for any player: the stock and the price the player pays. Nothing else is read."""
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    for line in render_list(read_inventory(args, pool=kwargs.get("pool"))):
        io.echo(line)
    return True


def render_ledger(rows: list) -> list:
    if not rows:
        return ["No transactions yet."]
    ordered = sorted(rows, key=lambda r: str(r.get("dateposted", "")), reverse=True)
    lines = ["Accounting log (newest first):"]
    for r in ordered:
        lines.append(f"  {str(r.get('dateposted', ''))[:19]}  {r.get('transactiontype', ''):<22}"
                     f" {int(r.get('amount', 0)):>8}  {r.get('description', '')}")
    return lines


def main(args, **kwargs) -> bool:
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False
    pool = kwargs.get("pool")
    # Access first: a sysop is admitted without any read. Anyone else must be the owner, which needs one read of the
    # shop record. A refusal reads nothing else.
    if member.checkflag(args, "SYSOP", moniker=player.moniker, **kwargs) is True:
        owner = read_owner(args, pool=pool)
    else:
        owner = read_owner(args, pool=pool)
        if owner is None or owner != player.moniker:
            io.echo("Only a sysop or the owner of the Iron Works may view this.", level="error")
            return False
    for line in render_inventory(read_inventory(args, pool=pool)):
        io.echo(line)
    io.echo(f"Owner: {owner or 'none'}")
    for line in render_ledger(read_ledger(args)):
        io.echo(line)
    return True
