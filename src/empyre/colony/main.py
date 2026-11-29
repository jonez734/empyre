# @since 20220729

from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def stats(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("you do not exist! go away!")
        return False

    colony = kwargs["colony"] if "colony" in kwargs else None

    util.heading("colony stats")
    io.echo(f"{colony.moniker} (#{player.moniker})")
    io.echo(f"Coins:       {player.coins}")
    io.echo(f"Grain:      {player.grain}")
    io.echo(f"Tax Rate:   {player.taxrate}%")
    io.echo(f"Serfs:      {colony.serfs}")
    io.echo(f"Nobles:     {colony.nobles}")
    io.echo(f"Imports:    {colony.imports}")
    io.echo(f"Ships:      {colony.ships}")
    io.echo(f"Navigators: {player.navigator}")
    io.echo(f"Colonies:   {player.colonies}")


def main(args, **kwargs):
    player = kwargs["player"] if "player" in kwargs else None
    if player is None:
        io.echo("you do not exist! go away!", level="error")
        return False

    io.echo(f"empyre.colony.main.100: {player.colonies=}", level="debug")

    if player.colonies > 0:
        io.echo(
            f"colony trip... {util.pluralize(player.colonies, 'colony', 'colonies')}{{f6}}"
        )
    else:
        return True

    io.echo(
        "King George wishes you a safe and prosperous trip to your %s{f6}"
        % (util.pluralize(player.colonies, "colony", "colonies", quantity=False))
    )

    def run(key, title):
        io.echo(title)

    def leave_colony(_state=None):
        io.echo("X -- exit")

    done = False
    while not done:
        options = colony_menu_options(run, quit_action=leave_colony)
        # The prompt lists each key with its label, built from the same options, so it cannot drift.
        shown = " ".join(
            f"{{var:optioncolor}}[{o.letter}]{{var:promptcolor}} {o.label}"
            for o in options
            if o.letter != "X"
        )
        choice = read_menu(
            f"{shown} {{var:optioncolor}}[X]{{var:promptcolor}} Exit{{var:promptcolor}}: {{var:inputcolor}}",
            options,
            state=player,
            mode="key",
            default="C",
            reader=io.inputchoice,
        )
        if choice.key in ("C", "X"):
            done = True

    return True


def colony_menu_options(run, quit_action=None):
    """The colony menu as menu_next options. C continues and leaves; X also exits, with Q as its alias.

    ``run(key, title)`` is called for the digits 1-4. C and the exit leave the menu.
    """
    return [
        MenuOption(letter="C", label="Continue", action=lambda _s: None),
        MenuOption(letter="1", label="Grain", action=lambda _s: run("1", "grain")),
        MenuOption(letter="2", label="Serf", action=lambda _s: run("2", "serfs")),
        MenuOption(letter="3", label="Noble", action=lambda _s: run("3", "nobles")),
        MenuOption(letter="4", label="Navigator", action=lambda _s: run("4", "navigators")),
        MenuOption(
            letter="X",
            label="Exit",
            aliases=("Q",),
            action=quit_action or (lambda _s: None),
        ),
    ]
