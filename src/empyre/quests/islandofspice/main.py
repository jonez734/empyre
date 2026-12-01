# Quest 6: Search for the Island of Spice. Reward: 20 tons of spices (mdl.emp.delx3.txt:50550).
# The archive narrative (win6.txt) says 40 tons; the code wins, so 20 tons is used.

from bbsengine6 import io

from .. import reward, roll

# Archive gate for quests 1-8: mdl.emp.delx3.txt:50419, a d20 won on 1-5.
SPEC_DICE = [(20, 1)]
WIN_AT_OR_BELOW = 5


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    if roll.attempt(args, SPEC_DICE, WIN_AT_OR_BELOW, **kwargs) is True:
        reward.grant(args, player, "spices", 20, "Island of Spice quest reward")
        return True

    io.echo("You failed to complete this quest.")
    return False
