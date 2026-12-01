"""Integer random draws for empyre, all through bbsengine6.util.diceroll.

util.diceroll(sides) returns an int from 1 to sides. Empyre's draws are ranges (randint(lo, hi)) or fractions of a
quantity (the archive's int(rnd(1)*N)). Both reduce to diceroll, so this module is the only place that does the
arithmetic.
"""

from bbsengine6 import util


def die(sides):
    """One roll, 1..sides, as an int."""
    value = util.diceroll(sides)
    assert isinstance(value, int)
    return value


def between(lo, hi):
    """An int from lo to hi inclusive, like random.randint(lo, hi). An empty range (hi < lo) is an error."""
    if hi < lo:
        raise ValueError(f"empty range: {lo}..{hi}")
    return lo + die(hi - lo + 1) - 1


def fraction(n):
    """An int from 0 to n-1 inclusive: the archive's int(rnd(1)*n). Returns 0 when n is 0 or less."""
    if n <= 0:
        return 0
    return die(n) - 1



def fraction_of_one():
    """A float in [0, 1) at 1/1000 resolution, from diceroll: stands in for the archive's rnd(1).

    util.diceroll is integer-only, so a continuous rnd(1) is approximated on a 1000-step grid. Formulas that take the
    float and then truncate to an int lose at most one part in a thousand of their scale.
    """
    return (die(1000) - 1) / 1000
