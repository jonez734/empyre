from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu
from .. import lib as libempyre
from .. import playerstatus
from . import lib


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    subparser = kwargs.get("subparser")
    if subparser is not None:
        subparser.add_argument(
            "--choice",
            type=str,
            default=None,
            help="Town menu hotkey (C/L/P/R/T/X/Y) to auto-select",
        )
        return None
    return None


# (key, title, module-or-callable). Kept in order; the help rows and the options come from this table.
TOWN_MENU = (
    ("C", "Cyclone's Natural Disaster Bank :bank:", "naturaldisasterbank"),
    ("L", "Lucifer's Den :fire:", "lucifersden"),
    ("P", "Soldier Promotion to Noble :prince:", "soldierpromotion"),
    ("R", "Realtor's Advice :house:", "realtorsadvice"),
    ("T", "Change Tax Rate :receipt:", "changetaxrate"),
    ("X", "Train Serfs to Soldiers :military-helmet:", "trainsoldiers"),
    ("Y", "Your Status", "playerstatus"),
)


def town_menu_options(run, quit_action=None):
    """The town menu as menu_next options. ``run(key, title, target)`` runs the chosen entry.

    Q is the exit and is protected: the menu is read with protected=("Q",), so X stays "Train Serfs".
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
    options.append(
        MenuOption(
            letter="Q",
            label="Return to the Empyre",
            action=quit_action or (lambda _state: None),
        )
    )
    return options


def main(args, **kwargs):
    player = kwargs.get("player", None)
    if player is None:
        io.echo("You do not exist! Go Away!", level="error")
        return False

    def offered(target):
        """A callable entry is always offered; a module name only when it passes checkmodule."""
        return callable(target) or lib.checkmodule(args, target, **kwargs)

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
            "{/all}{optioncolor}[Q]{/all} {labelcolor}Return to the Empyre :door:{/all}{f6}"
        )

    def run(key, title, target):
        if not offered(target):
            return
        io.echo(title)
        if callable(target):
            target(args, **kwargs)
        else:
            lib.runmodule(args, target, **kwargs)

    def quit_town(_state=None):
        io.echo(":door: {green}Return to the Empyre{/all}")

    done = False
    while not done:
        libempyre.setbottombar(args, "town menu", player=player)
        player.adjust()
        player.save()
        menu()
        targets = {key: target for key, _title, target in TOWN_MENU}
        options = [o for o in town_menu_options(run, quit_action=quit_town)
                   if o.letter == "Q" or offered(targets[o.letter])]
        # The prompt lists the offered keys, as the old io.inputchoice prompt did: "town [(Q)CLPRTXY]: ".
        keys = "".join(o.letter for o in options if o.letter != "Q")
        prompt = f"{{promptcolor}}town [{{optioncolor}}(Q){keys}{{promptcolor}}]: {{inputcolor}}"
        choice = read_menu(
            prompt,
            options,
            state=player,
            mode="key",
            default="Q",
            help=townhelp,
            reader=io.inputchoice,
            protected=("Q",),
        )
        if choice.key == "Q":
            done = True
    return True
