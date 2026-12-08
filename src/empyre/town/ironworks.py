"""The Iron Works: the town shop that sells cannons and cannonballs (handbook/todo/cannonball-supply.md).

Pure rules. The price is town.cannonball_price in empyre.json (default 2 coins a ball). A purchase needs the coins and
adds to the player's own stock. An install moves balls from the player into one of the island's forts, up to the fort's
cap. Coins and stock are written by the caller, inside its transaction.
"""

import json
from pathlib import Path

CONFIG_FILE = "empyre.json"
DEFAULT_PRICE = 2
DEFAULT_CANNON_PRICE = 50


def ball_price(path=None) -> int:
    """town.cannonball_price, default 2 coins. A value below one falls back to the default."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = int(cfg.get("town", {}).get("cannonball_price", DEFAULT_PRICE))
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT_PRICE
    return value if value >= 1 else DEFAULT_PRICE


def cannon_price(path=None) -> int:
    """town.cannon_price, default 50 coins. A value below one falls back to the default."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        value = int(cfg.get("town", {}).get("cannon_price", DEFAULT_CANNON_PRICE))
    except (OSError, ValueError, TypeError, AttributeError):
        return DEFAULT_CANNON_PRICE
    return value if value >= 1 else DEFAULT_CANNON_PRICE


def buy_cannons(count: int, have: int) -> int:
    """The player's cannon count after buying ``count``. A purchase must be at least one cannon."""
    if int(count) < 1:
        raise ValueError("buy at least one cannon")
    return int(have) + int(count)


def cost(count: int, price: int) -> int:
    return int(count) * int(price)


def can_afford(coins: int, cost: int) -> bool:
    return int(coins) >= int(cost)


def buy(balls: int, have: int) -> int:
    """The player's stock after buying ``balls``. A purchase must be at least one ball."""
    if int(balls) < 1:
        raise ValueError("buy at least one cannonball")
    return int(have) + int(balls)


def install(player_balls: int, fort_balls: int, amount: int, cap: int) -> tuple:
    """Move up to ``amount`` balls from the player into a fort, never past the fort's ``cap``.

    Returns (player_balls_left, fort_balls_after). Refused when the player does not hold ``amount``.
    """
    if int(amount) < 1:
        raise ValueError("install at least one cannonball")
    if int(amount) > int(player_balls):
        raise ValueError("you do not have that many cannonballs")
    room = max(int(cap) - int(fort_balls), 0)
    moved = min(int(amount), room)
    return int(player_balls) - moved, int(fort_balls) + moved


# The town's cannonball shop: the menu entry (key B). Uses the rules above and cannonball_db for the purchase.
from bbsengine6 import io  # noqa: E402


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
    from . import cannonball_db

    price = ball_price()
    io.echo(f"Cannonballs cost {price} coins each.")
    raw = io.inputinteger("{promptcolor}How many cannonballs? {inputcolor}", 0, **kwargs)
    if raw is None or raw < 1:
        io.echo("No cannonballs bought.", level="info")
        return True
    result = cannonball_db.buy_balls(args, player.moniker, count=raw, price=price, pool=kwargs.get("pool"))
    io.echo(result["message"], level="success" if result["success"] else "error")
    return result["success"]


# ---- Stock: finite cannons and cannonballs (handbook/todo/ironworks-inventory.md) ----

STOCK_ITEMS = ("cannons", "cannonballs")


def starting_stock(path=None) -> dict:
    """town.ironworks.start_cannons and start_cannonballs from empyre.json. Missing or negative counts are zero."""
    try:
        cfg = json.loads(Path(path or CONFIG_FILE).read_text(encoding="utf-8"))
        block = cfg.get("town", {}).get("ironworks", {})
    except (OSError, ValueError, TypeError, AttributeError):
        block = {}
    out = {}
    for item in STOCK_ITEMS:
        try:
            value = int(block.get(f"start_{item}", 0))
        except (TypeError, ValueError):
            value = 0
        out[item] = max(value, 0)
    return out


def can_sell(stock: int, count: int) -> bool:
    """A sale needs the stock to cover it. Sold out means no sale."""
    return int(count) <= int(stock)


def deplete(stock: int, count: int) -> int:
    """The stock left after selling ``count``. Refused when it would go below zero."""
    if int(count) > int(stock):
        raise ValueError("not enough stock")
    return int(stock) - int(count)


def restock(stock: int, count: int, sysop: bool) -> int:
    """The stock after a sysop adds ``count``. Only a sysop may restock, and it must add at least one."""
    if sysop is not True:
        raise PermissionError("only a sysop may restock the Iron Works")
    if int(count) < 1:
        raise ValueError("restock at least one")
    return int(stock) + int(count)
