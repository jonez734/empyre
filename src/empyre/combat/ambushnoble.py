
from bbsengine6 import io, util

from ..dice import fraction_of_one


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        return False

    otherplayer = kwargs["otherplayer"] if "otherplayer" in kwargs else None

    util.heading("ambush noble")

    if player.soldiers < 1:  # x(21)
        io.echo("You do not have any soldiers!")
        return True

    # if k(6)<2ork(21)<20orx(6)<1then a$=c2$+"{f5}None Found!":sys c(.):goto 50091
    if otherplayer.nobles < 2 or otherplayer.soldiers < 20 or player.nobles < 1:
        io.echo("No Nobles found!")
        return True

    if fraction_of_one() * player.soldiers < fraction_of_one() * otherplayer.soldiers * 1.7:
        io.echo("Their guards foil your plans!")
        # @see mdl.emp.delx3.txt
        x = int(fraction_of_one() * (player.soldiers * 0.3)) + 1
        player.soldiers -= x

    player.adjust()
    player.save()
    # x=int(rnd(1)*(x(21)*.3)+1):x(21)=x(21)-x:if x(21)<.then x(21)=.

    return True
