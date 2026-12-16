"""One sign-in and player load for the main menu and for subcommands.

open_session() signs the member in through bed. load_player() selects the member's player for the run. The main menu
and run_game() both call these, so 'empyre town' and 'empyre quests' get the same player and pool the menu does.
"""

from bbsengine6 import bank, database, io
from bbsengine6.member.lib import migrate_legacy_credits

from . import auth
from . import player as libplayer


def open_session(args, pool):
    """Sign in through bed. Returns the moniker, or None after printing why sign-in failed.

    The pool is the caller's; it is passed for symmetry with load_player and is not used for the sign-in itself.
    """
    moniker = auth.authenticate(args)
    if moniker is None:
        io.echo("empyre: sign-in refused or bed unavailable", level="error")
        return None

    # Authentication sets the current moniker. bbsengine6.startup.main runs before auth, so the member's legacy credits
    # migrate here, on the post-auth session connection. The generic helper names neither this app nor its pool.
    from .bank_install import POOL_ACCOUNT

    try:
        with database.connect(args, pool=pool, auto_commit=False) as conn:
            result = migrate_legacy_credits(
                args,
                moniker,
                pool_account=POOL_ACCOUNT,
                initial_amount=bank.get_starting_balance(),
                conn=conn,
            )
            if result.get("success") is True:
                conn.commit()
            else:
                conn.rollback()
                io.echo(
                    f"empyre: bank migration for {moniker!r} pending: {result.get('message', result.get('reason', 'refused'))}",
                    level="error",
                )
    except Exception as exc:
        # A migration failure is retried next authenticated session. It must not strand the member out of the game.
        io.echo_traceback(f"empyre.session.open_session.bank_migration: {exc}")
        io.echo(f"empyre: bank migration for {moniker!r} pending; login continues", level="error")
    return moniker


def load_player(args, pool, moniker):
    """The member's player for this run, chosen the same way the main menu chooses it."""
    return libplayer.select(args, membermoniker=moniker, pool=pool)
