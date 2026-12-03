from bbsengine6 import io

from .. import reward, roll

# @since 20220731 created quests.raidpiratecamp.py

# Archive gate for quests 1-8: mdl.emp.delx3.txt:50419, a d20 won on 1-5.
SPEC_DICE = [(20, 1)]
WIN_AT_OR_BELOW = 5

# Archive reward: win1.txt:20 "You gain 30,000 gold!!"
REWARD_COINS = 30000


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
        return reward.grant(args, player, "coins", REWARD_COINS, "Raid Pirate Camp quest reward")

    io.echo("You failed to complete this quest.")
    return False
