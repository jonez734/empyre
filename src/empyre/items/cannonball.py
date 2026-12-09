"""Cannonballs: the fort stock that is spent in an island fight (handbook/todo/cannon-spending.md).

Each round the attacker loses, the island's forts fire q cannonballs, taken from the forts holding the most first.
A fort with no cannonballs does not fire. Cannons (the guns) are not destroyed here; that is deferred.
"""

from copy import deepcopy

from empyre.fort.lib import fort_resource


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
