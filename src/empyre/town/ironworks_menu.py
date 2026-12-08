"""The Iron Works menu (menu_next). Town key I opens it.

Options (handbook/todo/ironworks-menu.md):
  C  Buy cannons         -- sell to the player at the retail price (the shop's stock falls)
  B  Buy cannonballs     -- the same, for cannonballs
  S  Sell to the shop    -- a player sells cannons or cannonballs to the Iron Works at its buy price
  R  Restock             -- sysop only: add stock without coins
  X  Leave the Iron Works (Q as an alias), as in every empyre menu

Rules live in ironworks.py; purchases and sales in cannonball_db.py. Each option's action runs its screen.
"""

from bbsengine6 import io
from bbsengine6.menu_next import MenuOption, read_menu

from . import cannonball_db
from . import ironworks

# (key, label, sysop_only). The table is the single source of the menu's keys, labels and who sees them.
IRONWORKS_MENU = (
    ("C", "Buy cannons", False),
    ("B", "Buy cannonballs", False),
    ("S", "Sell cannons or cannonballs to the Iron Works", False),
    ("R", "Restock the Iron Works (sysop)", True),
)
EXIT_LABEL = "Leave the Iron Works"


def ironworks_options(run, sysop: bool, owner: bool = False, quit_action=None):
    """The Iron Works options as menu_next MenuOptions. ``run(key)`` runs the chosen screen. Restock is included only for
    a sysop; X is the exit, with Q as its alias."""
    options = []
    for key, label, sysop_only in IRONWORKS_MENU:
        if sysop_only and not sysop:
            continue
        options.append(
            MenuOption(
                letter=key,
                label=label,
                sysop_only=sysop_only,
                action=(lambda _state, k=key: run(k)),
            )
        )
    if sysop or owner:
        options.append(
            MenuOption(
                letter="V",
                label="View the Iron Works inventory and accounts",
                action=(lambda _state: run("V")),
            )
        )
    options.append(
        MenuOption(
            letter="X",
            label=EXIT_LABEL,
            aliases=("Q",),
            action=quit_action or (lambda _state: None),
        )
    )
    return options


def _ask_count(prompt: str, **kwargs):
    count = io.inputinteger(prompt, 0, **kwargs)
    if count is None or count < 1:
        return None
    return count


def _buy(args, player, item: str, key: str, kwargs) -> bool:
    price = ironworks.cannon_price() if item == "cannons" else ironworks.ball_price()
    io.echo(f"{item.capitalize()} cost {price} coins each.")
    count = _ask_count(f"{{promptcolor}}How many {item}? {{inputcolor}}", **kwargs)
    if count is None:
        io.echo("Nothing bought.", level="info")
        return True
    fn = cannonball_db.buy_cannons if item == "cannons" else cannonball_db.buy_balls
    result = fn(args, player.moniker, count=count, price=price, pool=kwargs.get("pool"))
    io.echo(result["message"], level="success" if result["success"] else "error")
    return result["success"]


def _sell(args, player, kwargs) -> bool:
    item_key = io.inputchar("{promptcolor}Sell [C]annons or cannon[B]alls to the shop: {inputcolor}", "CB", "", **kwargs)
    item = {"C": "cannons", "B": "cannonballs"}.get(item_key)
    if item is None:
        io.echo("Nothing sold.", level="info")
        return True
    price = ironworks.buy_price(item)
    io.echo(f"The Iron Works pays {price} coins each.")
    count = _ask_count(f"{{promptcolor}}How many {item} to sell? {{inputcolor}}", **kwargs)
    if count is None:
        io.echo("Nothing sold.", level="info")
        return True
    result = cannonball_db.sell_to_ironworks(args, player.moniker, item, count, price=price, pool=kwargs.get("pool"))
    io.echo(result["message"], level="success" if result["success"] else "error")
    return result["success"]


def _restock(args, kwargs) -> bool:
    item_key = io.inputchar("{promptcolor}Restock [C]annons or cannon[B]alls: {inputcolor}", "CB", "", **kwargs)
    item = {"C": "cannons", "B": "cannonballs"}.get(item_key)
    if item is None:
        return True
    count = _ask_count(f"{{promptcolor}}How many {item} to add? {{inputcolor}}", **kwargs)
    if count is None:
        io.echo("Nothing restocked.", level="info")
        return True
    result = cannonball_db.restock(args, item, count, sysop=True, pool=kwargs.get("pool"))
    io.echo(result["message"], level="success" if result["success"] else "error")
    return result["success"]


def run_option(args, player, key: str, **kwargs) -> bool:
    """Run one Iron Works screen by its key."""
    if key == "C":
        return _buy(args, player, "cannons", key, kwargs)
    if key == "B":
        return _buy(args, player, "cannonballs", key, kwargs)
    if key == "S":
        return _sell(args, player, kwargs)
    if key == "R":
        return _restock(args, kwargs)
    if key == "V":
        from . import ironworks_info
        return ironworks_info.main(args, player=player, **kwargs) is True
    return True
