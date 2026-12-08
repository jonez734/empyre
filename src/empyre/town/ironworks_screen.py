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
    from bbsengine6 import member
    sysop = member.checkflag(args, "SYSOP", **kwargs) is True
    choices = "CBX" + ("R" if sysop else "")
    prompt = "[C]annons, cannon[B]alls, or [X] to leave" + (", [R]estock" if sysop else "")
    choice = io.inputchar(f"{{promptcolor}}{prompt}: {{inputcolor}}", choices, "X", **kwargs)
    if choice in ("", "X"):
        return True
    if choice == "R":
        from . import cannonball_db as _db
        item = io.inputchar("{promptcolor}Restock [C]annons or cannon[B]alls: {inputcolor}", "CB", "", **kwargs)
        name = {"C": "cannons", "B": "cannonballs"}.get(item)
        if name is None:
            return True
        count = io.inputinteger(f"{{promptcolor}}How many {name} to add? {{inputcolor}}", 0, **kwargs)
        if count is None or count < 1:
            io.echo("Nothing restocked.", level="info")
            return True
        result = _db.restock(args, name, count, sysop=True, pool=kwargs.get("pool"))
        io.echo(result["message"], level="success" if result["success"] else "error")
        return result["success"]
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
