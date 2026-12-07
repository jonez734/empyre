# Quest: Ask the Mermaid of the Reef. Reward: 10 tons of timber from the wrecks, and 5,000 gold through the bank.
# The archive has no mermaid quest; the reward amounts are chosen here (10 tons is the cost of two forts, and 5,000 is
# small against the archive's 30,000-gold raid). The gate uses the early-quest rule (mdl.emp.delx3.txt:50419).

from bbsengine6 import io

from .. import reward, roll

# Archive gate for quests 1-8: mdl.emp.delx3.txt:50419, a d20 won on 1-5.
SPEC_DICE = [(20, 1)]
WIN_AT_OR_BELOW = 5

TIMBER_TONS = 10
GOLD = 5000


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
        reward.grant(args, player, "timber", TIMBER_TONS, "Mermaid quest reward (wreck timber)")
        reward.grant(args, player, "coins", GOLD, "Mermaid quest reward (wreck gold)")
        return True

    io.echo("The mermaid will not be moved by you today.")
    return False
