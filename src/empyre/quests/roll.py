"""Quest success rolls, built on bbsengine6.util.diceroll.

A quest's success is a declarative spec: a set of dice and a threshold. The roll sums the dice and the quest is won when
the total is at or below ``win_at_or_below``. ``win_probability`` gives the exact chance from the same spec, so a test
can check the stated odds without rolling.

After the roll, a sysop may override the result with a prompt (a debugging mechanism). Non-sysops get the roll alone.

Archive source: archive/empire6/mdl.emp.delx3.txt:50419 is ``if int(rnd*20)+1 > 5`` then the quest fails, which is a
d20 won on 1-5.
"""

from fractions import Fraction

from bbsengine6 import io, member, util


def roll_total(dice):
    """Roll each (sides, count) group and return the sum of every die."""
    total = 0
    for sides, count in dice:
        if count == 1:
            value = util.diceroll(sides)
            assert isinstance(value, int)
            total += value
        else:
            values = util.diceroll(sides, count, "list")
            assert isinstance(values, list)
            total += sum(values)
    return total


def win_probability(dice, win_at_or_below):
    """Exact probability of success for the spec, as a Fraction."""
    ways = {0: 1}
    for sides, count in dice:
        for _ in range(count):
            nxt = {}
            for total, n in ways.items():
                for face in range(1, sides + 1):
                    nxt[total + face] = nxt.get(total + face, 0) + n
            ways = nxt
    cells = sum(ways.values())
    wins = sum(n for total, n in ways.items() if total <= win_at_or_below)
    return Fraction(wins, cells)


def attempt(args, dice, win_at_or_below, **kwargs):
    """Roll the quest and return True when it is won.

    The roll decides. A sysop is then offered a prompt to override the result, for debugging.
    """
    total = roll_total(dice)
    won = total <= win_at_or_below
    io.echo(f"{{var:labelcolor}}quest roll: {{var:valuecolor}}{total}{{var:labelcolor}}", level="debug")

    if member.checkflag(args, "sysop", **kwargs) is True:
        return io.inputboolean(
            "{var:promptcolor}sysop override, quest completed? {var:optioncolor}[Yn]{var:promptcolor}: {var:inputcolor}",
            "Y" if won else "N",
            **kwargs,
        )
    return won
