# Quest 8: Look for the Mountain-Side Ship. Reward: 6 cannons (win8.txt, mdl.emp.delx3.txt:50570).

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
        reward.grant(args, player, "cannons", 6, "Mountain-Side Ship quest reward")
        return True

    io.echo("You failed to complete this quest.")
    return False
