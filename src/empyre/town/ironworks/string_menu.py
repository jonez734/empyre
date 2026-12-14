"""The Iron Works top-level menu, as a string menu (handbook/todo/ironworks-data-driven.md).

inputchoice over B (buy), S (sell), X (leave), and R (sysop restock) and V (info, owner or sysop). B and S then ask
for an item with inputshopitemname (tab completion; name or unique prefix). Nothing is read in key mode.
"""

from bbsengine6 import io

from . import cannonball_db
from . import info
from .lib import SHOP as IRON_WORKS_SHOP
from .prompt import inputshopitemname


def choice_letters(sysop: bool, owner: bool) -> str:
    """The top-level letters offered to this player, in display order. X always leaves."""
    letters = "BSL?"
    if sysop or owner:
        letters += "O"
    return letters + "X"


def confirm_sale(item: str, count: int, unit: int, total: int, direction: str) -> bool:
    """Show what the transaction will charge, then ask yes or no. Only an explicit yes returns True; a no, or a cancelled
    prompt, returns False and the caller changes nothing."""
    verb = "buy" if direction == "buy" else "sell"
    io.echo(f"{verb.capitalize()} {count} {item} at {unit} each: total {total}.")
    answer = io.inputboolean(f"{verb.capitalize()} {count} {item} for {total}? (yes/no) ", "N")
    return answer is True


def ask_count(prompt: str, **kwargs):
    count = io.inputinteger(prompt, 0, **kwargs)
    return None if count is None or count < 1 else count


def item_quote(args, item: str, direction: str, count: int, pool=None) -> dict:
    """The unit price and total for ``count`` of ``item``, read from the item row. A buy is at the sale price; a sell is
    at the buy-back price."""
    row = cannonball_db._item_row(args, item, pool=pool)
    unit = int(row["price"] if direction == "buy" else row["buyprice"])
    return {"unit": unit, "total": unit * int(count)}


def _buy(args, player, pool):
    item = inputshopitemname(args, pool=pool, prompt="Buy which item? ")
    if item is None:
        return
    count = ask_count(f"How many {item}? ")
    if count is None:
        io.echo("Nothing bought.", level="info")
        return
    quote = item_quote(args, item, "buy", count, pool=pool)
    if not confirm_sale(item, count, quote["unit"], quote["total"], "buy"):
        io.echo("Cancelled. Nothing was bought.", level="info")
        return
    result = cannonball_db.buy_item(args, player.moniker, item, count, confirmed_unit=quote["unit"], pool=pool)
    io.echo(result["message"], level="success" if result["success"] else "error")


def _sell(args, player, pool):
    item = inputshopitemname(args, pool=pool, prompt="Sell which item? ")
    if item is None:
        return
    count = ask_count(f"{{promptcolor}}How many {{valuecolor}}{item}{{promptcolor}} to sell? {{inputcolor}}")
    if count is None:
        io.echo("Nothing sold.", level="info")
        return
    quote = item_quote(args, item, "sell", count, pool=pool)
    if not confirm_sale(item, count, quote["unit"], quote["total"], "sell"):
        io.echo("Cancelled. Nothing was sold.", level="info")
        return
    result = cannonball_db.sell_item(args, player.moniker, item, count, confirmed_unit=quote["unit"], pool=pool)
    io.echo(result["message"], level="success" if result["success"] else "error")


def _shared_restock_add(args, item: str, count: int, pool=None) -> dict:
    """Restock ``item`` at the Iron Works through the shared shop restock (bbsengine6.shop.restock). Sysop only; takes no
    coins. The shared module refuses a non-sysop and an item the shop has no row for; this translates its result."""
    from bbsengine6 import database
    from bbsengine6.shop import restock as shop_restock

    with database.connect(args, pool=pool) as conn:
        result = shop_restock.add(conn, IRON_WORKS_SHOP, item, count, sysop=True)
        if result["success"]:
            conn.commit()
        else:
            conn.rollback()
    return result


def _restock(args, pool):
    item = inputshopitemname(args, pool=pool, prompt="Restock which item? ")
    if item is None:
        return
    count = ask_count(f"How many {item} to add? ")
    if count is None:
        io.echo("Nothing restocked.", level="info")
        return
    result = _shared_restock_add(args, item, count, pool=pool)
    io.echo(result["message"], level="success" if result["success"] else "error")


def show_help(**_kw) -> None:
    """The Iron Works help: the top-level letters, then the shop's prices (from the database, not config)."""
    io.echo("{/all}{f6}Welcome to the Iron Works.")
    io.echo("B buy  S sell  L list  ? or F1 help  R restock (sysop)  (X) leave")


HELP_FRAGMENT = "F1=Help"


def _default_registry():
    from bbsengine6 import bottombar
    return bottombar._resolve_registry()


def _target(registry):
    # An empty registry is falsy (__len__ is 0), so test for None rather than using "or".
    return _default_registry() if registry is None else registry


def add_help_fragment(registry=None) -> None:
    """Show F1=Help on the bottom bar while the shop runs. register() ignores a duplicate."""
    _target(registry).register(HELP_FRAGMENT)


def remove_help_fragment(registry=None) -> None:
    """Take F1=Help off the bottom bar when the shop exits."""
    _target(registry).unregister(HELP_FRAGMENT)




def run_loop(args, player, sysop: bool, owner: bool, pool=None) -> None:
    """Read a letter, run its action, and repeat until X. The prompt lists only the letters this player is offered."""
    letters = choice_letters(sysop=sysop, owner=owner)
    add_help_fragment()
    try:
        _shop_loop(args, player, letters, pool)
    finally:
        remove_help_fragment()


def _shop_loop(args, player, letters, pool):
    while True:
        choice = io.inputchoice(
            f"{{promptcolor}}iron works [{{optioncolor}}{letters}{{promptcolor}}]: {{inputcolor}}", letters, "X",
            help=show_help,
        )
        if choice in (None, "", "X"):
            return
        if choice == "?":
            # ? is the same help as F1: the prompt's help callback, run directly.
            show_help()
            continue
        if choice == "B":
            io.echo("Buy")
            _buy(args, player, pool)
        elif choice == "S":
            io.echo("Sell")
            _sell(args, player, pool)
        elif choice == "O":
            io.echo("Ironworks Office")
            from bbsengine6.shop import office as shop_office
            shop_office.office_main(args, player=player, shop=IRON_WORKS_SHOP, pool=pool)
#            from bbsengine6.shop import office as shop_office
#            # The owner's completer draws from empyre's players, not engine members (the Iron Works is an empyre module).
#            shop_office.office_main(args, player=player, shop=IRON_WORKS_SHOP, pool=pool, member_table="empyre.player")
        elif choice == "L":
            info.list_main(args, player=player, pool=pool)
