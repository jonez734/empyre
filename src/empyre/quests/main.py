import psycopg

from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from .. import lib as libempyre
from . import module
from . import text as qtext


def quest_menu_options(runnablequests, run, quit_action=None, help_action=None):
    """The quests menu as menu_next options, built from the runnable quests.

    Each runnable quest is a digit, mapped by its position: digit 1 is runnablequests[0], and so on.
    ``run(index)`` starts that quest. ? is always offered as help, not a quest; ``help_action`` shows it, and does
    nothing when none is given. X is the exit, with Q as its alias.
    """
    options = []
    for index, quest in enumerate(runnablequests):
        options.append(
            MenuOption(
                letter=str(index + 1),
                label=quest["title"],
                action=(lambda _state, i=index: run(i)),
            )
        )
    options.append(
        MenuOption(letter="?", label="Help", action=help_action or (lambda _state: None))
    )
    options.append(
        MenuOption(
            letter="X",
            label="Quit",
            aliases=("Q",),
            action=quit_action or (lambda _state: None),
        )
    )
    return options


# @see archive/empire6/emp.menu5.txt. One folder per quest, like town/. Only quests with a callback are runnable; the
# others are listed as not yet available until they have logic (see handbook/todo/quests-folders.md).
QUESTS = {
    "raidpiratecamp": {
        "title": "Raid the Pirate's Camp",
        "callback": "raidpiratecamp.main",
    },
    "hauntedcave": {
        "title": "Mystery of the Haunted Cave",
        "callback": "hauntedcave.main",
    },
    "rescuemaidensister": {
        "title": "Rescue the Maiden's Sister",
        "callback": "rescuemaidensister.main",
    },
    "questofgods": {"title": "The Quest of the Gods", "callback": "questofgods.main"},
    "evilcult": {"title": "Eradicate the Evil Cult", "callback": "evilcult.main"},
    "islandofspice": {
        "title": "Search for the Island of Spice",
        "callback": "islandofspice.main",
    },
    "birdcity": {
        "title": "Quest for the Legendary Bird City",
        "callback": "birdcity.main",
    },
    "mountainsideship": {
        "title": "Look for the Mountain-Side Ship",
        "callback": "mountainsideship.main",
    },
    "zircon": {
        "title": "Seek Arch-Mage Zircon's Help {yellow}{f6}    Warning: Zircon's help is a gamble!{/all}",
        "callback": "zircon.main",
    },
    "mermaid": {
        "title": "Ask the Mermaid of the Reef",
        "callback": "mermaid.main",
    },
}


QUEST_PAGE_SIZE = 20


def show_part_path(quest_key, part):
    """Show one part of a quest's markdown with io.echo_file, paged. A missing part shows nothing and returns False.

    echo_file pages with the terminal's More? prompt.
    """
    with qtext.path_part(quest_key, part) as path:
        if path is None:
            return False
        io.echo_file(str(path), page_size=QUEST_PAGE_SIZE, wordwrap=True)
    return True


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# @see empire6/mdl.emp.delx3.txt#L337
def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None


    def help(**kwargs):
        util.heading("quests")

        if args.debug is True:
            io.echo(f"runnablequests={runnablequests!r}", level="debug")

        index = 0
        for q in runnablequests:
            ch = chr(ord("1") + index)
            t = q["title"]
            io.echo(f"{{var:optioncolor}}[{ch}]{{var:valuecolor}} {t}")
            index += 1
        io.echo("{/all}")
        return

    runnablequests = []
    for key, q in QUESTS.items():
#        io.echo(f"empyre.quests.140: {q=}", level="debug")
        callback = q["callback"] if "callback" in q else None
#        io.echo("empyre.quests.100: callback=%r" % (callback), level="debug")
        if (
            callback is not None
            and module.checkmodule(args, callback, buildargs=False, **kwargs) is True
        ) is True:
#            io.echo("true")
            runnablequests.append({**q, "key": key})
#            io.echo("empyre.quests.120: added quest to list", level="debug")

    if args.debug is True:
        io.echo(f"{runnablequests=}" % (runnablequests), level="debug")

    def quest_run(index):
        quest = runnablequests[index]
        io.echo("%s -- %s" % (index + 1, quest["title"]))
        show_part_path(quest["key"], "description")

        try:
            won = module.runsubmodule(args, quest["callback"], **kwargs) is True
        except (ValueError, RuntimeError, psycopg.Error) as e:
            # A bad reward, a refused bank credit, or a failed save (database error): report it and return to the menu
            # instead of crashing. reward.grant has already reversed any coin credit at this point.
            io.echo(f"Quest could not be completed: {e}", level="error")
            return

        if won:
            if not show_part_path(quest["key"], "success"):
                io.echo("Quest Completed.")
        else:
            if not show_part_path(quest["key"], "fail"):
                io.echo("Quest Incomplete.")

        player.save()

    def quit_quests(_state=None):
        io.echo("Q -- quit")

    done = False
    while not done:
        libempyre.setbottombar(args, "quests", player=player)

        options = quest_menu_options(
            runnablequests,
            run=quest_run,
            quit_action=quit_quests,
            help_action=lambda _state: help(),
        )
        # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter not in ("X", "?"))
        shown = f"{keys}?" if keys else "?"
        choice = read_menu(
            f"{{var:promptcolor}}quest {{var:optioncolor}}[(X){shown}]{{var:promptcolor}}: {{var:inputcolor}}",
            options,
            state=player,
            mode="key",
            default="X",
            help=help,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True

    return
