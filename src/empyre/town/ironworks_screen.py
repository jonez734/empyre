"""The Iron Works screen (town key I): buy cannons or cannonballs. Rules in ironworks.py; purchases in cannonball_db.py."""

from bbsengine6 import io

from . import cannonball_db
from . import ironworks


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
    io.echo("{f6}Welcome to the Iron Works.")
    io.echo(f"Cannons cost {ironworks.cannon_price()} coins each.")
    io.echo(f"Cannonballs cost {ironworks.ball_price()} coins each.")
    choice = io.inputchar("{promptcolor}[C]annons, cannon[B]alls, or [X] to leave: {inputcolor}", "CBX", "X", **kwargs)
    if choice in ("", "X"):
        return True
    if choice == "C":
        count = io.inputinteger("{promptcolor}How many cannons? {inputcolor}", 0, **kwargs)
        if count is None or count < 1:
            io.echo("No cannons bought.", level="info")
            return True
        result = cannonball_db.buy_cannons(args, player.moniker, count=count,
                                           price=ironworks.cannon_price(), pool=kwargs.get("pool"))
    else:
        count = io.inputinteger("{promptcolor}How many cannonballs? {inputcolor}", 0, **kwargs)
        if count is None or count < 1:
            io.echo("No cannonballs bought.", level="info")
            return True
        result = cannonball_db.buy_balls(args, player.moniker, count=count,
                                         price=ironworks.ball_price(), pool=kwargs.get("pool"))
    io.echo(result["message"], level="success" if result["success"] else "error")
    return result["success"]
