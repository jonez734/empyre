import argparse

from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu
from bbsengine6.help_keys import add_help_fragment, help_option, remove_help_fragment
from .. import lib as libempyre
from .. import player as libplayer
from . import lib


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return True


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return lib.buildargs(args, **kwargs)


# (key, title, module-or-callable). Kept in order; the help rows and the options come from this table.
TOWN_MENU = (
    ("C", "Cyclone's Natural Disaster Bank :bank:", "naturaldisasterbank"),
    ("L", "Lucifer's Den :fire:", "lucifersden"),
    ("P", "Soldier Promotion to Noble :prince:", "soldierpromotion"),
    ("R", "Realtor's Advice :house:", "realtorsadvice"),
    ("T", "Change Tax Rate :receipt:", "changetaxrate"),
    ("E", "Train Serfs to Soldiers :military-helmet:", "trainsoldiers"),
    ("I", "Iron Works :hammer:", "ironworks.main"),
    ("Y", "Your Status", "status"),
)


def town_menu_options(run, quit_action=None, townhelp=None):
    """The town menu as menu_next options. ``run(key, title, target)`` runs the chosen entry.

    X is the exit, with Q as its alias. X is reserved for exit in every empyre menu.
    """
    options = []
    for key, title, target in TOWN_MENU:
        options.append(
            MenuOption(
                letter=key,
                label=title,
                module_path=target if isinstance(target, str) else None,
                action=(lambda _state, k=key, t=title, g=target: run(k, t, g)),
            )
        )
    # "?" is a listed option, shown with the rest. It runs the same help as F1 (the read loop's help=townhelp).
    options.append(help_option(townhelp or (lambda **kw: None)))
    options.append(
        MenuOption(
            letter="X",
            label="Exit Town",
            aliases=("Q",),
            action=quit_action or (lambda _state: None),
        )
    )
    return options


def main(args: argparse.Namespace, **kwargs) -> bool | None:
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    def offered(target):
        """A callable or "status" is always offered; a module name only when it passes checkmodule."""
        return callable(target) or target == "status" or lib.checkmodule(args, target, **kwargs)

    def townhelp(**kwargs):
        # Rows come from TOWN_MENU, the table the options are built from. Entries whose module is missing are
        # not printed, as before.
        for hotkey, description, target in TOWN_MENU:
            if offered(target):
                io.echo(f"{{optioncolor}}[{hotkey}]{{labelcolor}} {description}")

    # @see https://github.com/Pinacolada64/ImageBBS/blob/master/v1.2/games/empire6/plus_emp6_town.lbl#L130
    # @since 20200830
    def menu():
        util.heading("town menu")

        townhelp()

        io.echo(
            "{/all}{optioncolor}[X]{/all} {labelcolor}Exit Town :door:{/all}{f6}"
        )

    def run(key, title, target):
        if not offered(target):
            return
        io.echo(title)
        if target == "status":
            # Your Status is shared with the main menu, so it lives in the player module.
            libplayer.show_status(args, player, **kwargs)
        elif callable(target):
            target(args, **kwargs)
        else:
            lib.runmodule(args, target, **kwargs)

    def quit_town(_state=None):
        io.echo(":door: {green}Leaving town{/all}")

    add_help_fragment()
    done = False
    while not done:
        libempyre.setbottombar(args, "town menu", player=player)
        player.adjust()
        player.save()
        menu()
        targets = {key: target for key, _title, target in TOWN_MENU}
        # X (exit) and the help option (?) have no town target, so they are always offered. Every other option is a
        # town entry, offered only when its module passes the check.
        options = [o for o in town_menu_options(run, quit_action=quit_town, townhelp=townhelp)
                   if o.letter in ("X", "?") or offered(targets[o.letter])]
        # The prompt lists the offered keys with X (the exit) as the default: "town [(X)CLPRTEY]: ".
        keys = "".join(o.letter for o in options if o.letter != "X")
        prompt = f"{{promptcolor}}town [{{optioncolor}}(X){keys}{{promptcolor}}]: {{inputcolor}}"
        choice = read_menu(
            prompt,
            options,
            state=player,
            mode="key",
            default="X",
            help=townhelp,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True
        elif choice.key == "?":
            io.echo("Help")
            townhelp()

    remove_help_fragment()
    return True
