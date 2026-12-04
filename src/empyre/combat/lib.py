"""Combat helpers: the menu dispatcher, and the location-neutral round rule (archive plus_emp6_combat.lbl, attackarmy).

The round rule is location-neutral. A Force is soldiers, training, land, and what kind of thing it is ("player" or
"island"). The rule decides the outcome and never writes to a player or an island; the caller applies the outcome to
wherever the force lives. Mainland, island and sea combat share this rule, so only the caller differs.
"""

from dataclasses import dataclass

from .. import lib as libempyre
from ..dice import fraction, fraction_of_one


def runmodule(args, modulename, **kwargs):
    return libempyre.runmodule(args, f"combat.{modulename}", **kwargs)


# Each side's round strength is a share of its soldiers plus a training bonus (archive: 300 + training * 5).
BASE_STRENGTH = 300
TRAINING_STEP = 5
SHARE_OF_SOLDIERS = 0.08


@dataclass
class Force:
    moniker: str
    kind: str  # "player" or "island"
    soldiers: int
    training: int = 0
    land: int = 0


@dataclass
class Outcome:
    winner: str  # "attacker" or "defender"
    attacker_left: int
    defender_left: int
    land_taken: int = 0


def _share(soldiers: int) -> float:
    return int(soldiers * SHARE_OF_SOLDIERS)


def round_winner(attacker: Force, defender: Force, wz=None, ed=None, draw=None) -> str:
    """Who wins one round. Each side rolls its share of soldiers plus its training bonus; the higher total wins.

    ``draw`` supplies the rnd(1) values (default fraction_of_one), so a caller can supply its own dice.
    """
    draw = fraction_of_one if draw is None else draw
    wz = _share(attacker.soldiers) if wz is None else wz
    ed = _share(defender.soldiers) if ed is None else ed
    attack = (draw() * wz) + (draw() * (BASE_STRENGTH + attacker.training * TRAINING_STEP))
    defend = (draw() * ed) + (draw() * (BASE_STRENGTH + defender.training * TRAINING_STEP))
    return "attacker" if attack > defend else "defender"


def outcome_when_out(attacker: Force, defender: Force) -> str:
    """Whoever still has soldiers wins when the other side has none. With both out, the defender holds."""
    if attacker.soldiers < 1 and defender.soldiers < 1:
        return "defender"
    return "attacker" if defender.soldiers < 1 else "defender"


def land_taken(attacker: Force, defender: Force) -> int:
    """Land the attacker takes when they conquer: all of the defender's land, if the attacker's soldiers beat a random
    floor (archive: soldiers > fraction(defender land + 1))."""
    if attacker.soldiers > fraction(defender.land + 1):
        return defender.land
    return 0
