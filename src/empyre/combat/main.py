from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from datetime import datetime, timezone

from . import attacks_per_day as apd
from . import lib

from .. import lib as libempyre
from .. import player as libplayer


def _limit(**kwargs) -> int:
    return apd.attacks_per_day_limit(kwargs.get("config"))


def player_today(player, now=None):
    """The player's own calendar day: now in the member's timezone (engine.__member.tz), UTC when none is set."""
    tz_name = getattr(player, "tz", None)
    return apd.local_day(now or datetime.now(timezone.utc), tz_name)


def attack_allowed(player, today=None, limit=None) -> bool:
    """A player may attack while today's count is under the limit. A count from an earlier day does not carry over."""
    today = today or player_today(player)
    limit = apd.attacks_per_day_limit() if limit is None else limit
    count = apd.attacks_today(getattr(player, "attacksday", None), getattr(player, "attackstoday", None), today)
    return apd.may_attack(count, limit)


def record_attack_count(player, today=None, pool=None) -> None:
    """Count one attack for today on the player's row. Island attacks count inside their own transaction; the other
    attack kinds are counted here after they run."""
    today = today or player_today(player)
    day, count = apd.record_attack(getattr(player, "attacksday", None), getattr(player, "attackstoday", None), today)
    player.attacksday = day
    player.attackstoday = count


def run_attack(args, callback, *, limit=None, today=None, pool=None, **kwargs) -> bool:
    """Run one attack module through the attacks-per-day gate. A refused attack runs nothing and records nothing.

    The attacker is ``kwargs["player"]``; the module receives the same kwargs it always has.
    """
    player = kwargs["player"]
    if not attack_allowed(player, today=today, limit=limit):
        io.echo("You have used your attacks for today.", level="warn")
        return False
    ok = lib.runmodule(args, callback, **kwargs) is not False
    if ok:
        record_attack_count(player, today=today, pool=pool)
    return ok


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


MENU = (
    {"hotkey": "1", "label": "Attack Army", "callback": "attackarmy"},
    {"hotkey": "2", "label": "Attack Palace", "callback": "attackpalace"},
    {"hotkey": "3", "label": "Attack Nobles", "callback": "attacknobles"},
    {"hotkey": "4", "label": "Send Diplomat", "callback": "senddiplomat"},
    {"hotkey": "5", "label": "Joust", "callback": "joust"},
)


ISLAND_OPTION = {"hotkey": "I", "label": "Attack Island", "callback": "attackisland"}


def island_attack_enabled(path=None) -> bool:
    """combat.island_attack_enabled from empyre.json. Missing file or key means off: island attacks stay hidden until
    forts and cannonballs are decided (handbook/todo/forts-and-cannonballs.md)."""
    import json
    from pathlib import Path

    try:
        cfg = json.loads(Path(path or "empyre.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return cfg.get("combat", {}).get("island_attack_enabled") is True


def combat_menu_options(run, quit_action=None, help_action=None, island_attack=False):
    """The combat menu as menu_next options. ``run(callback, label)`` runs an attack.

    X is the exit, with Q and 6 as its aliases (Cease Fighting). ? is help, not an option. The island attack key (I)
    is offered only when ``island_attack`` is true, which the caller takes from island_attack_enabled().
    """
    entries = list(MENU)
    if island_attack:
        entries.append(ISLAND_OPTION)
    options = []
    for m in entries:
        options.append(
            MenuOption(
                letter=m["hotkey"],
                label=m["label"],
                module_path=m["callback"],
                action=(lambda _state, mm=m: run(mm["callback"], mm["label"])),
            )
        )
    options.append(
        MenuOption(
            letter="X",
            label="Cease Fighting",
            aliases=("Q", "6"),
            action=quit_action or (lambda _state: None),
        )
    )
    if help_action is not None:
        options.append(
            MenuOption(letter="?", label="Help", action=help_action)
        )
    return options


def combathelp(**kwargs):
    """The combat help: F1 and ? both print this, so the two keys always show the same text."""
    util.heading("Combat Menu")
    for m in MENU:
        io.echo(f"{{var:optioncolor}}[{m['hotkey']}]{{var:labelcolor}} {m['label']}")
    return


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    otherplayer = None

    def sneakattack():
        pass

    libempyre.setbottombar(args, "combat: select opponent", player=player)

    # Any member's player may be attacked, so the opponent is named by moniker rather than picked from
    # the attacker's own players.
    opponentmoniker = libplayer.inputplayername(
        f"{{var:promptcolor}}Attack Whom? >> {{var:inputcolor}}", noneok=True, args=args, **kwargs
    )
    if not opponentmoniker:
        io.echo("no attack.", level="info")
        return None

    otherplayer = libplayer.load(args, opponentmoniker, **kwargs)
    if not otherplayer:
        io.echo("failed to select opponent", level="error")
        return False

    if player.moniker == otherplayer.moniker:
        if (
            io.inputboolean(
                f"{{var:promptcolor}}it is unwise to attack yourself. are you sure?: {{var:inputcolor}}",
                "N",
                **kwargs,
            )
            is False
        ):
            io.echo("{f6}aborted{f6}")
            return True

    combathelp()

    done = False
    while not done:
        player.adjust()
        player.save()

        otherplayer.adjust()
        otherplayer.save()

        libempyre.setbottombar(args, "combat", player=player)

        # @see empire6/mdl.emp.delx3.txt#L91
        prompt = "{var:promptcolor}Combat Command {var:optioncolor}[1-6,?,X]{var:promptcolor}: {var:inputcolor}"

        def run(callback, label):
            io.echo(f"{{var:inputcolor}}{label}")
            if run_attack(args, callback, otherplayer=otherplayer, **kwargs) is False:
                io.echo("attack failed (module error or attacks used up)", level="error")

        def cease(_state=None):
            nonlocal done
            io.echo("{var:inputcolor}Cease Fighting")
            done = True

        def showhelp(_state=None):
            combathelp()

        read_menu(
            prompt,
            combat_menu_options(
                run,
                quit_action=cease,
                help_action=showhelp,
                island_attack=island_attack_enabled(),
            ),
            state=player,
            mode="key",
            default="X",
            help=combathelp,
            reader=io.inputchar,
        )
        io.echo("{/all}")
        otherplayer.adjust()
        otherplayer.save()

        player.adjust()
        player.save()
    return
