"""The Iron Works top-level menu, as a string menu (handbook/todo/ironworks-data-driven.md).

inputchoice over B (buy), S (sell), X (leave), and R (sysop restock) and V (info, owner or sysop). B and S then ask
for an item with inputshopitemname (tab completion; name or unique prefix). Nothing is read in key mode.
"""

from bbsengine6 import io

from . import cannonball_db
from . import info
from .lib import SHOP as IRON_WORKS_SHOP
from .prompt import inputshopitemname
from .. import lib as libempyre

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
    io.echo(f"{{labelcolor}}{verb.capitalize()} {{valuecolor}}{count} {item}{{labelcolor}} at {{valuecolor}}{unit}{{labelcolor}} each: total {{valuecolor}}{total}{{valuecolor}}.")
    answer = io.inputboolean(f"{{promptcolor}}Confirm? [{{optioncolor}}(Y)N{{promptcolor}}]", "N")
    return answer is True


def ask_count(prompt: str, **kwargs):
    count = io.inputinteger(prompt, 1, **kwargs)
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
    count = ask_count(f"{{promptcolor}}How many {item}? {{inputcolor}}")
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


# The F1=Help bottom bar fragment and its add/remove are bbsengine6's generic help (help_keys), shared by every menu.
from bbsengine6.help_keys import HELP_FRAGMENT, add_help_fragment, remove_help_fragment  # noqa: E402,F401


def run_loop(args, player, sysop: bool, owner: bool, pool=None) -> None:
    """Read a letter, run its action, and repeat until X. The prompt lists only the letters this player is offered."""
    letters = choice_letters(sysop=sysop, owner=owner)
    add_help_fragment()
    try:
        _shop_loop(args, player, letters, pool)
    finally:
        remove_help_fragment()



# The Iron Works layer over bbsengine6's generic shop office. The office is bbsengine6's; this only names the shop and
# reports a refusal. Paste this function, with its shop moniker, into any other menu that offers the office.
OFFICE_MODULE = "shop.office"
OFFICE_PACKAGE = "bbsengine6"


def run_office(args, *, player, pool) -> bool:
    """Run the generic shop office for the Iron Works. A refusal says why, from the module check.

    Calls empyre.lib directly. The town wrapper (town.lib) prefixes "town." and would look for empyre.town.shop.office.
    """
    # Three dots: from empyre.town.ironworks, "..lib" is empyre.town.lib (the town wrapper); "...lib" is empyre.lib.
    from ...lib import runmodule as _runmodule, refusal_reason as _refusal_reason, refusal_message as _refusal_message

    res = _runmodule(args, OFFICE_MODULE, packagename=OFFICE_PACKAGE,
                               pool=pool, player=player, shop=IRON_WORKS_SHOP)
    if res is True:
        return True
    reason = _refusal_reason(args, OFFICE_MODULE, packagename=OFFICE_PACKAGE) or "failed"
    io.echo(_refusal_message(f"{OFFICE_PACKAGE}.{OFFICE_MODULE}", reason), level="error")
    return False

def _shop_loop(args, player, letters, pool):
    while True:
        letters_prompt = letters.replace("X", "(X)")
        choice = io.inputchoice(
            f"{{promptcolor}}ironworks [{{optioncolor}}{letters_prompt}{{promptcolor}}]: {{inputcolor}}", letters, "X",
            help=show_help,
        )
        if choice in (None, "", "X"):
            return
        if choice == "?":
            # ? is the same help as F1: the prompt's help callback, run directly.
            io.echo("Help")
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
            run_office(args, player=player, pool=pool)
#            from bbsengine6.shop import office as shop_office
#            shop_office.office_main(args, player=player, shop=IRON_WORKS_SHOP, pool=pool)
#            from bbsengine6.shop import office as shop_office
#            # The owner's completer draws from empyre's players, not engine members (the Iron Works is an empyre module).
#            shop_office.office_main(args, player=player, shop=IRON_WORKS_SHOP, pool=pool, member_table="empyre.player")
        elif choice == "L":
            info.list_main(args, player=player, pool=pool)
