"""Exploring a sighted island: six outcomes (archive mdl.emp.delx2.txt:50531-50600, isle1-isle6).

Pure. ``roll_outcome`` picks 1..6 and ``apply_outcome`` returns the effect as a dict; the caller writes it. The lost
colony (outcome 3) is the only one that adds serfs as a colony, which is the census "Colony serfs" line.

Outcomes:
  1  buried chest             +90,000 gold
  2  volcano                  fleet damaged (no resource effect here)
  3  lost colony              +250 colony serfs, +30 soldiers, +3 nobles, +10 cannons
  4  pirate ambush            nobles and soldiers severely damaged (no gain)
  5  wild horses and timber   +100 horses, +20 tons timber
  6  cannibal attack          soldier losses (no gain)
"""

from empyre.dice import die

OUTCOMES = {
    1: {"gold": 90000},
    2: {},
    3: {"colony_serfs": 250, "soldiers": 30, "nobles": 3, "cannons": 10},
    4: {},
    5: {"horses": 100, "timber": 20},
    6: {},
}


def roll_outcome() -> int:
    """One explore roll, 1..6."""
    return die(6)


def apply_outcome(n: int) -> dict:
    """The effect of outcome ``n`` as a dict of resource gains. Unknown outcomes are an error."""
    if n not in OUTCOMES:
        raise ValueError(f"no explore outcome {n}")
    return dict(OUTCOMES[n])
