from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu

from .. import data
from .. import lib as libempyre
from . import module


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


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# @see empire6/mdl.emp.delx3.txt#L337
def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None

    # @see empire6/emp.menu5.txt
    quests = {
        "raidpiratecamp": {
            "title": "Raid the Pirate's Camp",
            "intro": "raidpiratecamp-intro.txt",
            "win": "raidpiratecamp-win.txt",
            "fail": "raidpiratecamp-fail.txt",
            "callback": "raidpiratecamp",
        },
        "hauntedcave": {
            "title": "Mystery of the Haunted Cave",
            "intro": "hauntedcave-intro.txt",
            "callback": "hauntedcave",
        },
        "rescuemaindenssister": {
            "title": "Rescue the Maiden's Sister",
            "callback": None,
        },
        "questofgods": {"title": "The Quest of the Gods", "callback": None},
        "evilcult": {"title": "Eradicate the Evil Cult", "callback": None},
        "islandofspice": {"title": "Search for the Island of Spice", "callback": None},
        "birdcity": {"title": "Quest for the Legendary Bird City", "callback": None},
        "mountainsideship": {
            "title": "Look for the Mountain-Side Ship",
            "callback": None,
            "win": "mountainsideship-win.txt",
        },
        "zircon": {
            "title": "Seek Arch-Mage Zircon's Help {yellow}{f6}    Warning: Zircon's help is a gamble!{/all}",
            "callback": "quests.zircon",
            "intro": "quest-zircon-intro.txt",
            #            "win": "zircon-win.txt",
            "fail": "zircon-fail.txt",
        },
    }

    def isquestcompleted():
        return io.inputboolean(
            "{var:promptcolor}quest completed? {var:optioncolor}[Yn]{var:promptcolor}: {var:inputcolor}",
            "Y",
            **kwargs,
        )

        if util.diceroll(20) > 7:
            return False
        return True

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
    for q in quests.values():
        io.echo("q=%r" % (q), level="debug")
        callback = q["callback"] if "callback" in q else None
        io.echo("empyre.quests.100: callback=%r" % (callback), level="debug")
        if (
            callback is not None
            and module.checkmodule(args, callback, buildargs=False, **kwargs) is True
        ) is True:
            io.echo("true")
            runnablequests.append(q)
            io.echo("empyre.quests.100: added quest to list", level="debug")

    if args.debug is True:
        io.echo(f"{runnablequests=}" % (runnablequests), level="debug")

    def quest_run(index):
        quest = runnablequests[index]
        io.echo("%s -- %s" % (index + 1, quest["title"]))
        #        if "intro" in quest:
        #            bbsengine.filedisplay(args, bbsengine.buildfilepath(lib.QUESTDIR, quest["intro"]))
        if "intro" in quest:
            util.filedisplay(
                args, data.get(quest["intro"])
            )  # bbsengine.buildfilepath(lib.QUESTDIR, quest["intro"]))  # data.get(quest["intro"]))

        if module.runsubmodule(args, quest["callback"], **kwargs) is True:
            if "win" in quest:
                util.filedisplay(
                    args, util.buildfilepath(libempyre.QUESTDIR, quest["win"])
                )
            else:
                io.echo("Quest Completed.")

        else:
            if "fail" in quest:
                util.filedisplay(
                    args, util.buildfilepath(libempyre.QUESTDIR, quest["fail"])
                )
            else:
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
