"""The Iron Works: the town shop that sells cannons and cannonballs (handbook/todo/cannonball-supply.md).

Pure rules: cost, stock, buy-back, and the fort install. Prices come from the database (empyre.__shop_item). A purchase needs the coins and
adds to the player's own stock. An install moves balls from the player into one of the island's forts, up to the fort's
cap. Coins and stock are written by the caller, inside its transaction.
"""

import json
from pathlib import Path

# The Iron Works' shop moniker and its bank account: the one place they are defined. Every Iron Works module imports
# them from here. The install seeds the same names (startup and bank_install), so a second literal could drift.
SHOP = "ironworks"
SHOP_ACCOUNT = "ironworks_bank"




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


# ---- Stock: finite cannons and cannonballs (handbook/todo/ironworks-inventory.md) ----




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


# ---- Restock: the Iron Works buys from players at a lower price than it sells (handbook/todo/ironworks-restock.md) ----



def buy_cost(count: int, price: int) -> int:
    """What the Iron Works pays for ``count`` items at ``price`` each."""
    return int(count) * int(price)


def can_buy_from_player(shop_coins: int, cost: int) -> bool:
    """The Iron Works can buy only what its own account can pay for."""
    return int(shop_coins) >= int(cost)


def add_stock(stock: int, count: int) -> int:
    """The stock after the Iron Works buys ``count`` from a player. Must be at least one."""
    if int(count) < 1:
        raise ValueError("buy at least one")
    return int(stock) + int(count)
