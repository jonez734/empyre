"""Cannonballs in a fort: the stock that is spent in an island fight, and the rule for installing balls from a player.

Each round the attacker loses, the island's forts fire q cannonballs, taken from the forts holding the most first. A fort with
no cannonballs does not fire. Cannons (the guns) are not destroyed here; that is deferred.

The cap is 10 balls per cannon, hard-coded until ``fort.cannonball_cap_per_cannon`` moves to empyre.json
(handbook/todo/cannonball-consolidation.md). The database install that uses install_amount is in fort/lib.py.
"""

from copy import deepcopy

from .lib import fort_resource

CANNONBALLS_PER_CANNON: int = 10


def cannonball_cap(cannons: int) -> int:
    """The most balls a fort with ``cannons`` cannons may hold."""
    return max(int(cannons), 0) * CANNONBALLS_PER_CANNON


def balls(fort: dict) -> int:
    """Cannonballs a fort holds."""
    return fort_resource(fort, "cannonballs")


def fire(forts: list, q: int) -> list:
    """Spend up to ``q`` cannonballs from the forts, most-stocked fort first. Returns new fort dicts; the input is not
    changed. The cannons on each fort are left as they are."""
    out = deepcopy(forts)
    remaining = max(int(q), 0)
    for fort in sorted(out, key=lambda f: balls(f), reverse=True):
        if remaining <= 0:
            break
        take = min(balls(fort), remaining)
        if take <= 0:
            continue
        fort["resources"]["cannonballs"] = {"value": balls(fort) - take}
        remaining -= take
    # Return in the original order, with the spent amounts applied.
    by_name = {f["moniker"]: f for f in out}
    return [by_name[f["moniker"]] for f in forts]


def defence_cannonballs(forts: list) -> int:
    """The cannonballs the island can fire this round (all the forts' cannonballs at the start of the round)."""
    return sum(balls(f) for f in forts)


def install_amount(have: int, held: int, amount: int, cap: int) -> tuple:
    """Move ``amount`` balls from a player holding ``have`` into a fort holding ``held``, never past ``cap``.

    Returns ``(left, after)``: the player's balls and the fort's balls after the install. Refused with ValueError, changing
    nothing, when ``amount`` is not positive, the player holds fewer than ``amount``, or the fort would go past ``cap``.
    """
    if amount <= 0:
        raise ValueError(f"amount must be positive, got {amount}")
    if amount > have:
        raise ValueError(f"you hold {have} cannonballs, cannot install {amount}")
    if held + amount > cap:
        raise ValueError(f"the fort holds {held} of {cap} cannonballs, cannot install {amount}")
    return have - amount, held + amount
