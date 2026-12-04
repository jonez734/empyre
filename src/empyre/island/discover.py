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


def new_island_resources() -> dict:
    """The resources a newly claimed island starts with, in the same shape as player resources."""
    return {"serfs": {"value": NEW_ISLAND_SERFS}}
