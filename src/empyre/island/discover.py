"""Island discovery on a voyage (handbook/todo/sail-and-discovery.md).

Archive rules, from mdl.emp.delx2.txt:50500-50600:

- A sighting needs at least one ship at sea. The archive's odds are 1 in 6.
- On a sighting the player explores or continues. Exploring rolls one of six outcomes. Outcome 1 is a chest of
  90,000 gold.
- Claiming an island costs 1000 coins plus a 0-200 roll, paid through the bank.
- A claimed island starts with 10 serfs.
"""

from empyre.dice import die, fraction

# A sighting is one face of a d6 (the archive's 1-in-6 odds).
SIGHTING_SIDES = 6
SIGHTING_FACE = 1

CLAIM_BASE_COST = 1000
CLAIM_ROLL = 201  # fraction(201) is 0..200, so the cost is 1000..1200.

NEW_ISLAND_SERFS = 10


def sighting(ships_at_sea: int) -> bool:
    """True when a voyage sights an uncharted island. Needs at least one ship at sea."""
    if ships_at_sea < 1:
        return False
    return die(SIGHTING_SIDES) == SIGHTING_FACE


def claim_cost() -> int:
    """Coins to settle a newly discovered island: 1000 plus a 0..200 roll."""
    return CLAIM_BASE_COST + fraction(CLAIM_ROLL)


def claim_blocked(resources) -> bool:
    """An island with soldiers on it cannot be claimed until they are defeated (island combat). Soldiers > 0 blocks."""
    entry = ((resources or {}).get("soldiers") or {})
    return int(entry.get("value") or 0) > 0


def island_acres_for_claim(path=None) -> int:
    """Acres for a newly claimed island, drawn from the configured bounds."""
    from empyre.island import lib as islandlib

    return islandlib.draw_island_acres(path)


def new_island_resources() -> dict:
    """The resources a newly claimed island starts with, in the same shape as player resources."""
    return {"serfs": {"value": NEW_ISLAND_SERFS}}


def choose(args, **kwargs) -> str:
    """Ask the player to explore (E) or continue (C) a sighted island. Anything other than E continues."""
    from bbsengine6 import io

    raw = io.inputstring("{promptcolor}island sighted! [E]xplore or [C]ontinue: {inputcolor}", "C", **kwargs)
    return str(raw or "C").strip().upper()[:1] or "C"


def claim_island(args, player, sea, cost, target=None, **kwargs) -> str:
    """Pay ``cost`` through the bank and claim an island at ``sea``.

    With ``target`` (an existing unowned island), that island is given to the player. Otherwise a new island row is made.
    Returns the island's moniker.
    """
    from bbsengine6 import database

    from bbsengine6 import bank
    from empyre.island import lib as islandlib

    bank_service = bank.BankService(args)
    result = bank_service.remove_funds(
        player.moniker, cost, transaction_type="island_claim", description="Settled a new island"
    )
    if not result.get("success", False):
        raise RuntimeError(result.get("message", "bank refused the settlement"))

    with database.connect(args, pool=kwargs.get("pool")) as c:
        with c.cursor() as cur:
            if target is not None:
                cur.execute(
                    "update empyre.__island set playermoniker = %s, discoveredbymoniker = %s, status = 'claimed', "
                    "datediscovered = now() where moniker = %s",
                    (player.moniker, player.moniker, target["moniker"]),
                )
                return target["moniker"]
            moniker = islandlib.next_island_moniker(args, pool=kwargs.get("pool"))
            cur.execute(
                "insert into empyre.__island (moniker, playermoniker, resources, status, datediscovered, "
                "discoveredbymoniker, location, acres) values (%s, %s, %s, %s, now(), %s, %s, %s)",
                (moniker, player.moniker, _json(new_island_resources()), "claimed", player.moniker, sea,
                 island_acres_for_claim()),
            )
            return moniker


def _json(value) -> str:
    import json

    return json.dumps(value)


def on_arrival(player, ships_at_sea: int, sea: str, args=None, **kwargs):
    """Run discovery when a ship reaches ``sea``. Returns the claimed island's moniker, or None.

    An unowned island already at the sea is the one explored; with none there, a new island is sighted. A defended
    island (soldiers present) cannot be claimed, so exploring it changes nothing and costs nothing.
    """
    from bbsengine6 import io

    from empyre.island import lib as islandlib

    existing = islandlib.find_unowned_island(args, sea, pool=kwargs.get("pool"))
    if existing is None and not sighting(ships_at_sea):
        return None
    io.echo("An uncharted island is sighted from the ship.")
    if choose(args, **kwargs) != "E":
        return None
    if existing is not None and claim_blocked(existing["resources"]):
        io.echo("The island is defended. Its soldiers must be defeated before it can be claimed.", level="error")
        return None
    name = claim_island(args, player, sea, claim_cost(), target=existing, **kwargs)
    if name is None:
        return None
    # Exploring rolls one of the six outcomes (explore.py). The lost colony's serfs land on the claimed island.
    outcome = roll_explore()
    colony = apply_colony(args, islandmoniker=name, outcome=outcome, pool=kwargs.get("pool"))
    # Carried to this play's end of turn report, which hands it to the census as "Colony serfs".
    if colony:
        player.island_colony = {**getattr(player, "island_colony", {}), **colony}
    return name


def roll_explore() -> int:
    """One explore roll, 1..6 (archive isle1-isle6)."""
    from empyre.island import explore

    return explore.roll_outcome()


def apply_colony(args, islandmoniker: str, outcome: int, pool=None) -> dict:
    """Apply the explore outcome's colony serfs to the island. Returns the colony map for the census."""
    from empyre.island import colony

    return colony.apply_explore_outcome(args, islandmoniker=islandmoniker, outcome=outcome, pool=pool)
