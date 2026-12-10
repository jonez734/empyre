"""Attacking an island (archive mdl.emp.delx2.txt:50304-50375).

The island is defended by its forts and cannons; the attacker by their ships and nobles. Each round is won by the side
with the higher strength (rnd(50) plus the force terms). The ratio q scales a round's cost when both sides are large.
Location-neutral: this module decides outcomes, and the caller writes them.
"""

from ..dice import fraction

# Archive gate: the island needs at least one fort and three cannons (50316).
MIN_FORTS = 1
MIN_CANNONS = 3

# Strength terms (50329-50330).
RND_RANGE = 50
SHIP_WEIGHT = 0.05
NOBLE_WEIGHT = 0.002
FORT_WEIGHT = 0.05
CANNON_WEIGHT = 0.002

# Ratio thresholds (50326-50327): both sides above a threshold multiplies the round's cost.
RATIO_STEPS = ((4000, 100), (2000, 50), (700, 20), (300, 10))


def attackable(island: dict) -> bool:
    """An island can be attacked only with at least one fort and three cannons."""
    return island.get("forts", 0) >= MIN_FORTS and island.get("cannons", 0) >= MIN_CANNONS


def ratio(attacker_soldiers: int, defender_soldiers: int) -> int:
    """The archive's ratio q: 1 unless both sides pass a threshold (300, 700, 2000, 4000 soldiers)."""
    for threshold, q in RATIO_STEPS:
        if attacker_soldiers > threshold and defender_soldiers > threshold:
            return q
    return 1


def rnd50() -> int:
    """The archive's rnd(1)*50: an integer from 0 to 49."""
    return fraction(RND_RANGE)


def attacker_strength(ships: int, nobles: int) -> float:
    return rnd50() + ships * SHIP_WEIGHT + nobles * NOBLE_WEIGHT


def defender_strength(forts: int, cannons: int) -> float:
    return rnd50() + forts * FORT_WEIGHT + cannons * CANNON_WEIGHT


def round_result(ships: int, nobles: int, forts: int, cannons: int) -> str:
    """Who wins one round: the attacker when their strength exceeds the island's (50331)."""
    if attacker_strength(ships=ships, nobles=nobles) > defender_strength(forts=forts, cannons=cannons):
        return "attacker"
    return "defender"


from dataclasses import dataclass


@dataclass
class Fight:
    winner: str  # "attacker" or "defender"
    forts_left: int
    attacker_soldiers_left: int
    rounds: int


def fight(attacker_soldiers: int, ships: int, nobles: int, forts: int, cannons: int, island_soldiers: int = 0) -> Fight:
    """Rounds until the island is taken (no forts left) or the attacker is spent (no soldiers left).

    A round won by the attacker destroys q forts; a round lost costs the attacker q soldiers (50332-50334). The ratio q
    is set once from both sides' soldiers, as the archive does. Refused when the island cannot be attacked.
    """
    if not attackable({"forts": forts, "cannons": cannons}):
        raise ValueError("this island has no fort, or too few cannons, to attack")
    # Archive 50325: the defence in soldier terms is forts * 10 plus the island's soldiers (k = k(13)*10 + k(22)).
    q = ratio(attacker_soldiers, forts * 10 + island_soldiers)
    soldiers = attacker_soldiers
    rounds = 0
    while forts > 0 and soldiers > 0:
        rounds += 1
        if round_result(ships=ships, nobles=nobles, forts=forts, cannons=cannons) == "attacker":
            forts = max(forts - q, 0)
        else:
            soldiers = max(soldiers - q, 0)
    winner = "attacker" if forts == 0 else "defender"
    return Fight(winner=winner, forts_left=forts, attacker_soldiers_left=soldiers, rounds=rounds)


@dataclass
class FortFight:
    winner: str
    forts_left_list: list  # the forts still standing, with their cannonballs after the fight
    attacker_soldiers_left: int
    rounds: int
    cannonballs_spent: int


def fight_with_forts(attacker_soldiers: int, ships: int, nobles: int, forts: list, island_soldiers: int = 0) -> FortFight:
    """The island fight with cannonballs spent (user decision, handbook/todo/cannon-spending.md).

    Same rounds as ``fight``. Each round the attacker loses, the island's forts fire q cannonballs, most-stocked fort
    first (cannonballs.fire). A round won by the attacker destroys q forts and spends none. Cannons are counted as the
    defence strength, and are not destroyed (deferred).
    """
    from empyre.fort import cannonball as cannonballs

    cannons = sum(int(((f.get("resources") or {}).get("cannons") or {}).get("value") or 0) for f in forts)
    count = len(forts)
    if not attackable({"forts": count, "cannons": cannons}):
        raise ValueError("this island has no fort, or too few cannons, to attack")
    q = ratio(attacker_soldiers, count * 10 + island_soldiers)
    soldiers = attacker_soldiers
    rounds = 0
    spent = 0
    current = list(forts)
    while current and soldiers > 0:
        rounds += 1
        if round_result(ships=ships, nobles=nobles, forts=len(current), cannons=cannons) == "attacker":
            # A won round destroys the first q forts in the order given (the same order the loot takes them in).
            current = current[q:] if q < len(current) else []
        else:
            before = cannonballs.defence_cannonballs(current)
            current = cannonballs.fire(current, q)
            spent += before - cannonballs.defence_cannonballs(current)
            soldiers = max(soldiers - q, 0)
    winner = "attacker" if not current else "defender"
    return FortFight(
        winner=winner,
        forts_left_list=current,
        attacker_soldiers_left=soldiers,
        rounds=rounds,
        cannonballs_spent=spent,
    )
