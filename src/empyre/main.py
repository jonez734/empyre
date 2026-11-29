from bbsengine6 import io, util, database
from bbsengine6.menu_next import MenuOption, read_menu

from . import lib
from . import _version
from . import player as libplayer

# @see plus_emp6_startturn.lbl
# @since 20200913
# @since 20220729 - submodule


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


# (key, title, module, emoji). The title and emoji are what the menu draws; see main_menu_options().
MAIN_MENU = (
    ("I", "Instructions", "instructions", ""),
    ("M", "Maintenance", "maint", ":maint:"),
    ("N", "News", "shownews", ":newspaper:"),
    ("L", "List Players", "maint.listplayers", ""),
    ("P", "Play Empyre", "play", ""),
    ("T", "Town Activities", "town", ":building:"),
    ("Y", "Your Status", "status", ""),
)


def main_menu_options(run, quit_action=None):
    """The main menu as menu_next options.

    ``run(module, emoji, key, title)`` is called when a key is chosen and runs the module
    (the caller captures args, kwargs, player and pool). The exit is X, with Q as its alias,
    so key mode's protected pair is used as is.
    """
    options = []
    for key, title, module, emoji in MAIN_MENU:
        options.append(
            MenuOption(
                letter=key,
                label=title,
                module_path=module,
                action=(lambda _state, k=key, t=title, m=module, e=emoji: run(m, e, k, t)),
            )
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


def main(args, **kwargs):
    if args.debug is True:
        io.echo(f"empyre.main.100: {args=}", level="debug")

    io.echo(f"empyre.main.100: {kwargs.get('pool')=}", level="debug")

    def mainmenuhelp(**kwargs):
        # The rows come from MAIN_MENU, the same table the options are built from, so they cannot drift.
        for key, title, _module, emoji in MAIN_MENU:
            io.echo(
                f"{{/all}}{{optioncolor}}[{key}]{{/all}} {{valuecolor}} {title} {emoji}"
            )
        io.echo(f"{{F6}}{{optioncolor}}[Q]{{/all}}{{valuecolor}} Quit :door:{{/all}}")

    io.echo(f"empyre.main.400: {args=} {kwargs=}")
    util.heading("empyre")

    io.echo(
        f"database: {args.databasename} host: {args.databasehost}:{args.databaseport}",
        level="debug",
    )

    # The game only checks the install; it never installs. `empyre --install` runs as a superuser.
    from .startup import main as startup_main

    with database.context_pool(args, dbname=args.databasename) as _pool, database.connect(args, pool=_pool) as _conn:
        if startup_main.verify(args, conn=_conn) is not True:
            io.echo(f"empyre: not installed or incomplete; run 'empyre --install' as a superuser", level="critical")
            return False

    try:
        with database.context_pool(args, dbname=args.databasename) as pool:
            # bed owns the login and the session. The member is the one bed authenticated, not the OS login.
            # The same sign-in runs for subcommands (see empyre.session), so the two paths cannot drift.
            from . import session

            authenticated = session.open_session(args, pool)
            if authenticated is None:
                return False

            lib.setbottombar(
                args,
                f"empyre {_version.datestamp} githash {_version.githash}",
                player=None,
                pool=pool,
            )

            currentmembermoniker = authenticated
            io.echo(f"main.300: {currentmembermoniker=}", level="debug")
            if currentmembermoniker is False:
                io.echo("empyre.main.200: you do not exist! go away!", level="error")
                return False

            currentplayer = libplayer.select(
                args, membermoniker=currentmembermoniker, pool=pool, **kwargs
            )
            if currentplayer is None:
                io.echo(f"empyre.main.220: no player selected", level="info")
                return True

            done = False
            while not done:
                # io.echo(f"empyre.main.320: {currentplayer=}", level="debug")
                if currentplayer is not None:
                    currentplayer.adjust()
                    currentplayer.save()

                lib.setbottombar(
                    args,
                    f"empyre {_version.datestamp} git {_version.githash}",
                    player=currentplayer,
                    pool=pool,
                )

                util.heading("main menu")

                io.echo()

                mainmenuhelp()
                #            io.echo(f"mainmenu.100: {currentplayer.moniker=}", level="debug")
                try:
                    if currentplayer is not None:
                        ranktitle = libplayer.getranktitle(
                            args, currentplayer.rank
                        ).title()
                        prompt = f"{{promptcolor}}Your command, {ranktitle.title()} {currentplayer.moniker}? {{inputcolor}}"
                    else:
                        prompt = f"{{promptcolor}}Your command? {{inputcolor}}"

                    def run(module, emoji, key, title):
                        io.echo(f"{emoji}{{optioncolor}}{key}{{normalcolor}} -- {title}{{/all}}")
                        if module == "status":
                            # Your Status is shared with the town menu, so it lives in the player module.
                            res = libplayer.show_status(args, currentplayer, pool=pool, **kwargs)
                        else:
                            res = lib.runmodule(
                                args,
                                module,
                                player=currentplayer,
                                pool=pool,
                                **kwargs,
                            )
                        io.echo()
                        return res

                    def quit_game(_state=None):
                        io.echo(":door: {optioncolor}Q{labelcolor} -- quit game{/all}")

                    choice = read_menu(
                        prompt,
                        main_menu_options(run, quit_action=quit_game),
                        state=currentplayer,
                        mode="key",
                        default="X",
                        help=mainmenuhelp,
                        reader=io.inputchoice,
                        refused=lambda module, reason: io.echo(
                            lib.refusal_message(module, reason), level="error"
                        ),
                        reason_for=lambda module: lib.refusal_reason(args, module, **kwargs),
                    )
                    if choice.key == "X":
                        # quit_game already printed the quit line when X or Q was chosen.
                        done = True
                        break
                except EOFError:
                    io.echo("{/all}*EOF*")
                    return True
                except KeyboardInterrupt:
                    io.echo("{/all}*INTR*")
                    return True

            currentplayer.save()
    finally:
        # unregister empyre's bottombar fragments on exit so the bottombar
        # does not bleed empyre state into the console/bbs loop. Only
        # empyre's own items are removed; other modules' fragments are
        # preserved.
        lib._unregister_empyre_fragments()
    return True
