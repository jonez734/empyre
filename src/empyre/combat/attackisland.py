"""Attack an island (combat menu option I, only when combat.island_attack_enabled is true).

Asks for an island moniker and runs the lock-and-commit attack (combat/island_commit.py). Refusals (own island, unowned,
no fort or cannon) are shown as messages; a busy lock says so and keeps the turn.
"""

from bbsengine6 import io

from . import island_commit
from .. import player as libplayer


def has_turn_left(player) -> bool:
    """A player may attack an island while turns remain today (player.TURNSPERDAY). play.py spends the turn once per
    play; an attack does not spend another, so at the cap the attack is refused."""
    return player.turncount < libplayer.TURNSPERDAY


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    player = kwargs.get("player")
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    if not has_turn_left(player):
        io.echo("You have no turns left today. The island will have to wait.", level="warn")
        return False

    islandmoniker = io.inputstring("{promptcolor}Attack which island? {inputcolor}", "", **kwargs)
    islandmoniker = (islandmoniker or "").strip()
    if not islandmoniker:
        io.echo("no attack.", level="info")
        return None

    try:
        result = island_commit.attack_island(args, player.moniker, islandmoniker, pool=kwargs.get("pool"))
    except ValueError as e:
        io.echo(str(e), level="error")
        return False
    except LookupError:
        io.echo(f"no island named {islandmoniker}.", level="error")
        return False

    if result["result"] == "busy":
        io.echo("The island is busy with another attack. Your turn is kept.", level="warn")
        return False
    io.echo(f"Attack result: {result['result']}.", level="info")
    return True
