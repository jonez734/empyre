
from bbsengine6 import io, util
from ..dice import fraction, fraction_of_one
from . import lib as combatlib


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# The dice for each round come from this module, so tests that patch fraction_of_one and fraction still steer the round.
def _draw():
    return fraction_of_one()


# @see https://github.com/Pinacolada64/ImageBBS/blob/e9f033af1f0b341d0d435ee23def7120821c3960/v1.2/games/empire6/plus_emp6_combat.lbl#L74
def pre_battle(args, attacker: str, target: str, timeout: float = 30, **kwargs) -> str:
    """Before a battle, warn an online target and give them a chance to answer.

    Returns "fight" when the battle should run now (target offline, or no response within the timeout), and "held" when
    the target answered. A held battle is not fought this turn.
    """
    from . import presence

    if not presence.is_online(args, target, **kwargs):
        return "fight"
    message_id = presence._send_id_for(args, attacker, target, **kwargs)
    if message_id is None:
        return "fight"
    if presence.await_response(args, message_id, timeout=timeout, **kwargs):
        return "held"
    return "fight"


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("You do not exist! Go Away!")
        return False

    otherplayer = kwargs["otherplayer"] if "otherplayer" in kwargs else None
    if otherplayer is None:
        io.echo("Your oponent does not exist!")
        return False

    # An online target is warned first. If they answer, the battle is held this turn. Without a database there is no
    # presence to check, so the battle runs as before.
    if kwargs.get("pool") is not None:
        if pre_battle(args, player.moniker, otherplayer.moniker, pool=kwargs["pool"]) == "held":
            io.echo(f"{otherplayer.moniker} answered. The battle is held.", level="info")
            return True

    def update():
        io.echo(
            "%s: %s %s: %s"
            % (
                player.moniker,
                util.pluralize(player.soldiers, "soldier", "soldiers"),
                otherplayer.moniker,
                util.pluralize(otherplayer.soldiers, "soldier", "soldiers"),
            )
        )
        return

    _ff = 1

    _pv = 0  # player victory

    _sr = otherplayer.soldiers  # aka 'wa'
    _sg = player.soldiers

    a2 = 20
    b2 = 20

    a = 0

    _sr = otherplayer.soldiers
    _sg = player.soldiers

    done = False
    while not done:
        if a == 5:
            a = 0
            res = player.getresource("soldiers")
            io.echo(
                "%s: %s   %s: %s"
                % (
                    player.moniker,
                    util.pluralize(player.soldiers, **res),
                    otherplayer.moniker,
                    util.pluralize(otherplayer.soldiers, **res),
                )
            )
        a += 1

        if player.soldiers < 1:
            player.soldiers = 0
            io.echo("You have no soldiers!")
            break

        if otherplayer.soldiers < 1:
            otherplayer.soldiers = 0
            io.echo("Your opponent has no soldiers!")
            break

        wz = int(player.soldiers * 0.08)  # 8% of total
        ed = int(otherplayer.soldiers * 0.08)
        # The round rule (archive: rnd(1)*wz + rnd(1)*(300+z9*5) > rnd(1)*ed + rnd(1)*(300+og*5)) lives in combat/lib.py.
        attacker = combatlib.Force(moniker=player.moniker, kind="player", soldiers=player.soldiers, training=player.training, land=player.land)
        defender = combatlib.Force(moniker=otherplayer.moniker, kind="player", soldiers=otherplayer.soldiers, training=otherplayer.training, land=otherplayer.land)
        if combatlib.round_winner(attacker, defender, wz=wz, ed=ed, draw=_draw) == "attacker":
            otherplayer.soldiers -= 1  # ew -= 1
            b2 -= 1
            a2 = 20
            if otherplayer.soldiers > 0 and b2 > 0:
                # another round
                continue

            # at this point, either otherplayer.soldiers == 0 or b2 == 0
            _bn = 1  # when > 0, shows player attributes
            if player.soldiers > fraction(otherplayer.land + 1):
                io.echo("You conquered their land!")
                player.land += otherplayer.land
                otherplayer.land = 0
                break
        else:
            player.soldiers -= 1
            a2 -= 1
            b2 = 20
            if player.soldiers > 0 and a2 > 0:
                continue
            player.soldiers = 0
            _pv = 1

        otherplayer.adjust()
        otherplayer.save()

        player.adjust()
        player.save()
