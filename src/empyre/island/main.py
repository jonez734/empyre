from bbsengine6 import io, util
from bbsengine6.menu_next import MenuOption, read_menu


def init(args, **kwargs):
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
    return None


def help(**kwargs):
    io.echo("[S]et sail to mainland")


def assemble_forts(args, islandmoniker, **kwargs):
    """Ask how many forts to build and build them from this island's timber (5 tons each, delx2.txt:50215-50219)."""
    from ..fort import lib as fortlib

    raw = io.inputstring("{promptcolor}build how many forts? {inputcolor}", "", **kwargs)
    try:
        count = int(str(raw).strip())
    except (TypeError, ValueError):
        io.echo("Enter a number of forts.", level="error")
        return False
    if count <= 0:
        return False
    if fortlib.assemble(args, islandmoniker, count, **kwargs):
        io.echo(f"Built {count} fort(s) on {islandmoniker}.", level="success")
        return True
    io.echo("Not enough timber on this island for that many forts.", level="error")
    return False


def _ask_fort_and_amount(prompt_amount, **kwargs):
    """Ask which fort and how many cannons. Returns (fort_moniker, amount) or None when the entry is not usable."""
    fort = io.inputstring("{promptcolor}fort moniker: {inputcolor}", "", **kwargs)
    if not fort or not str(fort).strip():
        return None
    raw = io.inputstring(f"{{promptcolor}}{prompt_amount}{{inputcolor}}", "", **kwargs)
    try:
        amount = int(str(raw).strip())
    except (TypeError, ValueError):
        io.echo("Enter a number of cannons.", level="error")
        return None
    if amount <= 0:
        return None
    return str(fort).strip(), amount


def _ensure_owner(args, islandmoniker, playermoniker, **kwargs) -> bool:
    """True when the player may work the island's forts. An unclaimed island is offered to the player first."""
    from ..fort import lib as fortlib

    owner = fortlib.fort_owner(args, islandmoniker, **kwargs)
    if owner == playermoniker:
        return True
    if owner is not None:
        io.echo("This island belongs to someone else.", level="error")
        return False
    if not io.inputboolean(f"{{promptcolor}}{islandmoniker} is unclaimed. Claim its forts? {{inputcolor}}", **kwargs):
        return False
    return fortlib.claim_unclaimed(args, islandmoniker, playermoniker, **kwargs)


def install_cannons_here(args, islandmoniker, ship, **kwargs):
    """Install cannons from the ship into one of the island's forts (up to fort.cannon_cap)."""
    from ..fort import lib as fortlib

    playermoniker = kwargs.get("player").moniker if kwargs.get("player") is not None else None
    if not _ensure_owner(args, islandmoniker, playermoniker, **kwargs):
        return False

    asked = _ask_fort_and_amount("install how many cannons? ", **kwargs)
    if asked is None:
        return False
    fortmoniker, amount = asked
    pool = kwargs.get("pool")
    fort = fortlib.load_fort(args, fortmoniker, pool=pool)
    if fort is None:
        io.echo(f"There is no fort {fortmoniker} here.", level="error")
        return False
    cap = fortlib.fort_cannon_cap()
    try:
        fortlib.transfer_install(
            args, ship.moniker, islandmoniker, fort, ship.manifest, amount, cap,
            playermoniker=playermoniker, pool=pool,
        )
    except (ValueError, PermissionError) as e:
        io.echo(str(e), level="error")
        return False
    io.echo(f"Installed {amount} cannon(s) in {fortmoniker}.", level="success")
    return True


def remove_cannons_here(args, islandmoniker, ship, **kwargs):
    """Take cannons from one of the island's forts onto the ship."""
    from ..fort import lib as fortlib

    playermoniker = kwargs.get("player").moniker if kwargs.get("player") is not None else None
    if not _ensure_owner(args, islandmoniker, playermoniker, **kwargs):
        return False

    asked = _ask_fort_and_amount("take how many cannons? ", **kwargs)
    if asked is None:
        return False
    fortmoniker, amount = asked
    pool = kwargs.get("pool")
    fort = fortlib.load_fort(args, fortmoniker, pool=pool)
    if fort is None:
        io.echo(f"There is no fort {fortmoniker} here.", level="error")
        return False
    try:
        fortlib.transfer_remove(
            args, ship.moniker, islandmoniker, fort, ship.manifest, amount,
            playermoniker=playermoniker, pool=pool,
        )
    except (ValueError, PermissionError) as e:
        io.echo(str(e), level="error")
        return False
    io.echo(f"Took {amount} cannon(s) from {fortmoniker}.", level="success")
    return True


def island_menu_options(run, quit_action=None):
    """The island menu as menu_next options. X is the exit, with Q as its alias.

    ``run(key, title)`` is called when S is chosen. S has no body yet, as before the conversion.
    """
    return [
        MenuOption(
            letter="S",
            label="Set sail to mainland",
            action=lambda _state: run("S", "Set sail to mainland"),
        ),
        MenuOption(
            letter="A",
            label="Assemble forts from timber",
            action=lambda _state: run("A", "Assemble forts from timber"),
        ),
        MenuOption(
            letter="C",
            label="Install cannons in a fort",
            action=lambda _state: run("C", "Install cannons in a fort"),
        ),
        MenuOption(
            letter="R",
            label="Remove cannons from a fort",
            action=lambda _state: run("R", "Remove cannons from a fort"),
        ),
        MenuOption(
            letter="X",
            label="Exit",
            aliases=("Q",),
            action=quit_action or (lambda _state: None),
        ),
    ]


# @see mdl.emp.delx3.txt#L337
def main(args, **kwargs):
    _player = kwargs["player"] if "player" in kwargs else None

    def run(key, title):
        if key == "A":
            # Build forts on the island the ship is at. The island is passed in by the caller, as the menu's context.
            island = kwargs.get("islandmoniker")
            if island is None:
                io.echo("You are not at an island.", level="error")
                return
            assemble_forts(args, island, **kwargs)
            return
        if key in ("C", "R"):
            island = kwargs.get("islandmoniker")
            ship = kwargs.get("ship")
            if island is None or ship is None:
                io.echo("You need a ship docked at an island.", level="error")
                return
            if key == "C":
                install_cannons_here(args, island, ship, **kwargs)
            else:
                remove_cannons_here(args, island, ship, **kwargs)
            return
        io.echo(title)

    done = False

    def quit_island(_state=None):
        io.echo("X -- exit")

    while not done:
        util.heading("island")
        options = island_menu_options(run, quit_action=quit_island)
        # The prompt lists the keys the menu offers, built from the same options, so it cannot drift.
        keys = "".join(o.letter for o in options if o.letter != "X")
        choice = read_menu(
            f"{{promptcolor}}island {{optioncolor}}[(X){keys}]{{promptcolor}}: {{inputcolor}}",
            options,
            state=_player,
            mode="key",
            default="X",
            help=help,
            reader=io.inputchoice,
        )
        if choice.key == "X":
            done = True

    return True
