"""Attack an island (combat menu option I, only when combat.island_attack_enabled is true).

Asks for an island moniker and runs the lock-and-commit attack (combat/island_commit.py). Refusals (own island, unowned,
no fort or cannon) are shown as messages; a busy lock says so and keeps the turn.
"""

from bbsengine6 import io

from . import island_commit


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
