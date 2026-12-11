import time
import locale

from bbsengine6 import bottombar, database, io
from bbsengine6.backend import checksuperuser

from . import lib as libempyre


def _connect_for_gate(args):
    """A connection for the superuser gate. Opens the pool and connection that the install runs on."""
    pool = database.getpool(args, dbname=args.databasename)
    return database.connect(args, pool=pool)


def _ensure_bank_and_shop(args, conn) -> bool:
    """Create the bank schema and the shop objects if they are missing (bbsengine6's checkbank). A rerun changes nothing."""
    from bbsengine6.backend import checkbank

    return checkbank.main(args, conn=conn) is True


def _require_zoid6_pool(args, conn) -> bool:
    """empyre's seeds are funded from zoid6's pool. Refuse, clearly, when zoid6 --install has not issued it."""
    from bbsengine6 import bank

    if bank.BankService(args).get_balance("zoid6_bank") <= 0:
        io.echo("{level.error}empyre --install: zoid6_bank has no pool; run 'zoid6 --install' first", level="error")
        return False
    return True


def run_install(args) -> int:
    """``empyre --install``: refuse unless the connecting role is a superuser, before any DDL.

    The gate is bbsengine6's checksuperuser (the role the connection runs as must have rolsuper). A refusal
    returns 1 and runs none of the install steps.
    """
    from .startup import checkempyre
    from .startup import main as startup_main

    # One connection serves the whole install, so the gate and every step run on the same session.
    with _connect_for_gate(args) as conn:
        if checksuperuser.main(args, conn=conn) is not True:
            io.echo(
                "{level.error}empyre --install: connecting role is not a superuser",
                level="error",
            )
            return 1
        if not _ensure_bank_and_shop(args, conn):
            io.echo("{level.error}empyre --install failed: bank and shop objects not created", level="error")
            return 1
        if checkempyre.main(args, conn=conn) is not True:
            io.echo("{level.error}empyre --install failed", level="error")
            return 1
        if startup_main.install_objects(args, conn=conn) is not True:
            io.echo("{level.error}empyre --install failed", level="error")
            return 1
        # empyre's message identity (empyre:message) owns the news feed's rate-limit row. Created once; a rerun is a no-op.
        from . import identity

        identity.ensure_empyre_identity(args, conn=conn)
        # Fund empyre_bank from zoid6's pool. Refused when zoid6 --install has not run; a rerun funds nothing.
        from . import bank_install

        if not _require_zoid6_pool(args, conn):
            return 1
        if bank_install.fund_app(args, "empyre").get("success") is not True:
            io.echo("{level.error}empyre --install failed: empyre_bank not funded", level="error")
            return 1
        # The trading counterparty accounts (barbarians for trade(), the Iron Works shop). Created at zero, once.
        if bank_install.create_counterparty_accounts(args).get("success") is not True:
            io.echo("{level.error}empyre --install failed: counterparty accounts not created", level="error")
            return 1
        # empyre's accounts are coins (the shop, barbarians, and empyre players not shared with casino). Idempotent.
        if bank_install.set_empyre_currency(conn).get("success") is not True:
            io.echo("{level.error}empyre --install failed: empyre accounts not set to coins", level="error")
            return 1
        # The Iron Works' own account (zero; its takings come from sales). Created once; a rerun changes nothing.
        if bank_install.create_iron_works(args, conn=conn).get("success") is not True:
            io.echo("{level.error}empyre --install failed: ironworks_bank not created", level="error")
            return 1
        # The barbarian market: an unowned shop on barbarians_bank, seeded once from RESOURCES and empyre.json.
        from .market import seed as market_seed
        if market_seed.create_market(args, conn=conn).get("success") is not True:
            io.echo("{level.error}empyre --install failed: market not seeded", level="error")
            return 1
        # The default sawmill: unowned, at mainland, funded from zoid6_bank. A rerun finds it and changes nothing.
        if bank_install.create_sawmill(args, conn=conn).get("success") is not True:
            io.echo("{level.error}empyre --install failed: sawmill not seeded", level="error")
            return 1
        # Each shop's one-time float from empyre_bank. A shop already seeded is left alone.
        from . import shop_float
        for shop in ("ironworks", "market"):
            if shop_float.create_shop_float(args, shop, conn=conn).get("success") is not True:
                io.echo(f"{{level.error}}empyre --install failed: {shop} float not seeded", level="error")
                return 1
        # Verify after the seeds: the accounts are coins and the objects are all present only once they have run.
        if startup_main.verify(args, conn=conn) is not True:
            io.echo("{level.error}empyre --install failed: objects are not all present", level="error")
            return 1
    io.echo("{level.ok}empyre --install complete", level="ok")
    return 0


def run_startup_check(args) -> int:
    """``empyre --startup``: the read-only verify. 0 when every object is installed, 1 otherwise."""
    from .startup import main as startup_main

    with _connect_for_gate(args) as conn:
        return 0 if startup_main.verify(args, conn=conn) is True else 1


def main_exit_code(args) -> int:
    """A normal run verifies the install first. A failed verify aborts with 1; the game does not start."""
    from .startup import main as startup_main

    with _connect_for_gate(args) as conn:
        if startup_main.verify(args, conn=conn) is not True:
            io.echo(
                "{level.error}empyre: not installed or incomplete; run 'empyre --install' as a superuser",
                level="error",
            )
            return 1
    return run_game(args)


# Subcommands that only show text. They run without a bed sign-in or a player.
NO_SIGNIN_SUBCOMMANDS = ("instructions",)


def _run_subcommand(args, module, subkwargs):
    """Run one subcommand with the same sign-in and player the main menu gets (see empyre.session)."""
    from . import session

    with database.context_pool(args, dbname=args.databasename) as pool:
        moniker = session.open_session(args, pool)
        if moniker is None:
            return False
        player = session.load_player(args, pool, moniker)
        if player is None:
            io.echo("empyre: no player for this member", level="error")
            return False
        return libempyre.runmodule(args, module, player=player, pool=pool, **subkwargs)


def run_game(args) -> int:
    """Run the module the command names: its subcommand, or the main menu when none is given. Returns the exit code."""
    locale.setlocale(locale.LC_ALL, "")
    time.tzset()
    try:
        subkwargs = {}
        if args._subparser is not None:
            for key in ("roll", "choice"):
                val = getattr(args, key, None)
                if val is not None:
                    subkwargs[key] = val
        module = args._subparser if args._subparser is not None else "main"
        if args._subparser is None or module in NO_SIGNIN_SUBCOMMANDS:
            # The main menu and text-only subcommands run without a bed sign-in or a player.
            return 0 if libempyre.runmodule(args, module, **subkwargs) is not False else 1
        return 0 if _run_subcommand(args, module, subkwargs) is not False else 1
    except KeyboardInterrupt:
        io.echo("{/all}*INTR*")
        return 0
    except EOFError:
        io.echo("{/all}*EOF*")
        return 0


def main():
    parser = libempyre.buildargs()
    args = parser.parse_args()

    if args._subparser is not None:
        args.modules = [args._subparser]

    bottombar.init()
    libempyre.init(args)

    try:
        if args.install:
            code = run_install(args)
        elif args.startup:
            code = run_startup_check(args)
        else:
            code = main_exit_code(args)
    finally:
        bottombar.shutdown()
    # The outcome is written after the bar is shut down, so the bar cannot clear it on a short terminal.
    if args.install or args.startup:
        if code == 0:
            io.echo("{level.ok}empyre: %s ok" % ("install" if args.install else "startup check"), level="ok")
        else:
            io.echo("{level.error}empyre: %s failed" % ("install" if args.install else "startup check"), level="error")
    raise SystemExit(code)


if __name__ == "__main__":
    main()
