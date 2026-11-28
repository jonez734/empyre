from bbsengine6 import io, util, member

from .. import lib as libempyre
from .. import player as libplayer


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return member.checkflag(args, "SYSOP", **kwargs)


def buildargs(args, **kwargs):
    return None


def mainthelp(args=None, **kwargs):
    buf = """{f6}{labelcolor}Maint Options:{/all}{f6}
{optioncolor}[D]{labelcolor} Auto-Reset
{optioncolor}[C]{labelcolor} bbs credit / empyre coin exchange rate
{optioncolor}[E]{labelcolor} Edit Player's profile
{optioncolor}[L]{labelcolor} List Players
{optioncolor}[R]{labelcolor} Reset Empyre
{optioncolor}[S]{labelcolor} Scratch News
{optioncolor}[Y]{labelcolor} Your Stats{f6}
{optioncolor}[X]{labelcolor} Quit
"""
    io.echo(buf)


def main(args, **kwargs):
    player = kwargs.get("player", None)
    sysop = member.checkflag(args, "SYSOP", **kwargs)
    done = False
    while not done:
        util.heading("maint")
        libempyre.setbottombar(args, "maint", **kwargs)
        mainthelp()
        ch = io.inputchar(
            "{promptcolor}maintenance: {inputcolor}",
            "XCELRSYQ",
            "X",
            help=mainthelp,
            **kwargs,
        )

        if ch == "Q" or ch == "X":
            io.echo("Quit")
            done = True
            continue
        elif ch == "D":
            io.echo("Auto-Reset (not implemented)")
            continue
        elif ch == "E":
            io.echo("Edit Player")
            p = libplayer.select(
                args, title="select player to edit", prompt="select player:", **kwargs
            )
            if p is None:
                continue
            libempyre.setbottombar(args, f"edit player {player.moniker}", player=player)
            p.edit()
            p.adjust()
            p.status()
            if (
                io.inputboolean(
                    "{promptcolor}save? {optioncolor}[{currentoptioncolor}Y{optioncolor}n]{promptcolor}: {inputcolor}",
                    "Y",
                    **kwargs,
                )
                is True
            ):
                p.save()
        elif ch == "L":
            io.echo("List Players")
            libempyre.runmodule(args, "maint.listplayers", **kwargs)
        elif ch == "P":
            io.echo("Play Empyre")
            if libempyre.runmodule(args, "play", **kwargs) is not True:
                io.echo("error running 'play' submodule", level="error")
        #            play(args, player)
        elif ch == "R":
            io.echo("Reset Empyre")
            libempyre.runmodule(args, "maint.resetempyre", **kwargs)
        elif ch == "S":
            io.echo("Scratch News")
            libempyre.runmodule(args, "maint.scratchnews", **kwargs)
        elif ch == "C":
            io.echo("bbs credit -> empyre coin exchange rate, not implemented")
        elif ch == "Y":
            if sysop is True:
                io.echo("Player Stats")
                playermoniker = libplayer.inputplayername(
                    "{promptcolor}player: {inputcolor}",
                    player.moniker,
                    verify=libplayer.verifyPlayerNameFound,
                    args=args,
                    **kwargs,
                )
            else:
                io.echo("Your stats")
                playermoniker = player.moniker
            if playermoniker is None:
                io.echo(f"player {playermoniker} not found.", level="error")
                continue
            p = libplayer.load(args, playermoniker, **kwargs)
            p.status()

    io.echo()
    return True
