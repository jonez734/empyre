from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from . import lib

from .. import lib as libempyre
from .. import player as libplayer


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
            if lib.runmodule(args, callback, otherplayer=otherplayer, **kwargs) is False:
                io.echo("attack failed (module error)", level="error")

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
