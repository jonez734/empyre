"""The island attack flow (archive mdl.emp.delx2.txt:50304-50375; handbook/todo/island-attack.md).

Pure: it decides the outcome and what a win or loss hands back. The caller locks the rows and writes them.
The fight itself is combat.island.fight.

Captured serfs: on a win, the crew takes island serfs // forts for each fort destroyed (archive 50337-50341).
A loss captures nothing and costs the attacker their soldiers.

Forts and cannonballs are not fully modelled yet; see handbook/todo/forts-and-cannonballs.md.
"""

from empyre.combat import island as combat_island
from empyre.dice import fraction

# The stock a win can take, in archive order (50337-50352): serfs, grain, cannons, gold, horses, spices, exports.
LOOT_KEYS = ("serfs", "grain", "cannons", "gold", "horses", "spices", "exports")


def stock_share(stock: dict) -> dict:
    """What a losing attacker loses from each stock item: int(rnd(1) * item), archive 50367."""
    return {k: fraction(int(v)) if int(v) > 0 else 0 for k, v in stock.items()}


def loot_from(island_stock: dict, forts_destroyed: int, forts: int) -> dict:
    """What a win takes: each item // forts, once per fort destroyed (archive 50337-50352)."""
    loot = {k: 0 for k in LOOT_KEYS}
    if forts <= 0 or forts_destroyed <= 0:
        return loot
    for k in LOOT_KEYS:
        loot[k] = int(island_stock.get(k, 0)) // forts * forts_destroyed
    return loot


def summarise(forts: list) -> dict:
    """Forts and total cannons for an island, from its empyre.__fort rows (cannons are in resources)."""
    cannons = sum(int(((f.get("resources") or {}).get("cannons") or {}).get("value") or 0) for f in forts)
    return {"forts": len(forts), "cannons": cannons}


def attack_plan(
    attacker: str,
    owner,
    forts: list,
    attacker_soldiers: int,
    island_serfs: int = 0,
    ships: int = 0,
    nobles: int = 0,
    island_soldiers: int = 0,
    islandmoniker: str = "",
    island_stock: dict | None = None,
    attacker_stock: dict | None = None,
) -> dict:
    """Resolve an attack on an island. Raises ValueError when the attack is not allowed."""
    if owner is None:
        raise ValueError("an unowned island cannot be attacked")
    if owner == attacker:
        raise ValueError("you cannot attack your own island")
    s = summarise(forts)
    if not combat_island.attackable({"forts": s["forts"], "cannons": s["cannons"]}):
        raise ValueError("this island has no fort, or too few cannons, to attack")

    outcome = combat_island.fight(
        attacker_soldiers=attacker_soldiers,
        ships=ships,
        nobles=nobles,
        forts=s["forts"],
        cannons=s["cannons"],
        island_soldiers=island_soldiers,
    )

    destroyed = s["forts"] - outcome.forts_left
    soldiers_lost = attacker_soldiers - outcome.attacker_soldiers_left

    if outcome.winner == "attacker":
        loot = loot_from(island_stock or {}, forts_destroyed=destroyed, forts=s["forts"])
        return {
            "winner": "attacker",
            "forts_destroyed": destroyed,
            "loot": loot,
            "captured_serfs": loot["serfs"],
            "captured_by_island": {islandmoniker: loot["serfs"]} if loot["serfs"] else {},
            "attacker_stock_lost": {},
            "soldiers_lost": soldiers_lost,
            "rounds": outcome.rounds,
        }

    # A loss: nothing comes off the island; the attacker's flotilla is hit and a share of their stock is lost.
    return {
        "winner": "defender",
        "forts_destroyed": destroyed,
        "loot": {k: 0 for k in LOOT_KEYS},
        "captured_serfs": 0,
        "captured_by_island": {},
        "attacker_stock_lost": stock_share(attacker_stock or {}),
        "soldiers_lost": soldiers_lost,
        "rounds": outcome.rounds,
    }
