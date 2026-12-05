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


class Side:
    """One side of a battle: any number of forces (players or islands) fighting together.

    A side with a single force is exactly the one-against-one case. The side keeps no state of its own: it reads its
    forces, and the caller writes outcomes to each force's owner.
    """

    def __init__(self, forces):
        self.forces = list(forces)

    @property
    def soldiers(self) -> int:
        return sum(f.soldiers for f in self.forces)

    def is_out(self) -> bool:
        """A side is out when none of its forces has soldiers left."""
        return all(f.soldiers < 1 for f in self.forces)

    def target(self):
        """The force a round is aimed at: the first one still standing, or None when the side is out."""
        for f in self.forces:
            if f.soldiers >= 1:
                return f
        return None


def round_between_sides(attackers: "Side", defenders: "Side", draw=None, round_fn=None):
    """One round between two sides. The attacker's strongest standing force fights the defender's first standing target.

    ``round_fn`` defaults to round_winner; it is a parameter so a caller (or a test) can substitute the rule.
    Returns the winner ("attacker" or "defender") and the defending force the round was aimed at.
    """
    round_fn = round_winner if round_fn is None else round_fn
    attacker = max((f for f in attackers.forces if f.soldiers >= 1), key=lambda f: f.soldiers, default=None)
    defender = defenders.target()
    if attacker is None or defender is None:
        return outcome_when_out(attacker or Force("", "player", 0), defender or Force("", "player", 0)), defender
    return round_fn(attacker, defender, draw=draw), defender


def battle_over(attackers: "Side", defenders: "Side") -> bool:
    """The battle ends when either side has no force left that can fight."""
    return attackers.is_out() or defenders.is_out()


MAX_SIDES: int = 2  # Combat is at most two parties for now; multi-party battles are future work.


class Battle:
    """A battle between exactly two sides. Each side may hold several forces; the battle never has more than two sides."""

    def __init__(self, sides):
        sides = list(sides)
        if len(sides) != MAX_SIDES:
            raise ValueError(f"a battle has exactly {MAX_SIDES} sides, got {len(sides)}")
        self.sides = sides

    @property
    def attackers(self) -> "Side":
        return self.sides[0]

    @property
    def defenders(self) -> "Side":
        return self.sides[1]

    def over(self) -> bool:
        return battle_over(self.attackers, self.defenders)
