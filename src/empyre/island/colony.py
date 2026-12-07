"""The lost-colony hook: explore outcome 3 puts 250 serfs on the island the player holds.

The serfs go into the island's stock (island.lib.add_resource) and are reported by the census as "Colony serfs", not as
births. colony_for_census hands the census its per-island figure for the play.
"""

from empyre.island import explore
from empyre.island.lib import add_resource

COLONY_OUTCOME = 3


def colony_for_census(outcome: int, islandmoniker: str) -> dict:
    """The census's colony map for this explore result: {island: serfs}, or {} when the outcome adds no colony."""
    effect = explore.apply_outcome(outcome)
    serfs = effect.get("colony_serfs", 0)
    return {islandmoniker: serfs} if serfs else {}


def apply_explore_outcome(args, islandmoniker: str, outcome: int, pool=None) -> dict:
    """Apply an explore outcome's island effects. Only the colony serfs land in island stock here; the other effects
    (gold, soldiers, nobles, cannons, horses, timber) belong to the player and are applied by the caller.

    Returns the colony map that the census should record for this play.
    """
    colony = colony_for_census(outcome, islandmoniker)
    serfs = colony.get(islandmoniker, 0)
    if serfs:
        add_resource(args, islandmoniker, "serfs", serfs, pool=pool)
    return colony
