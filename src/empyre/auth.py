"""Sign the member in through bed, as casino does, and set that member for the run.

bed owns the login and the session. A run first asks bed whether this terminal's stored session token is still good
(reconnect); a good token signs in with no prompt. Only a token error (expired, revoked, invalid, another bed instance,
or garbled) falls through to bed's password prompt. empyre does not check passwords and does not start a bbsengine6
session.
"""

from __future__ import annotations

import argparse

from bbsengine6 import io
from bbsengine6.member import lib as member_lib

# bed's reconnect error codes for a stored token that is no good. Any of these means: ask for the password.
_TOKEN_ERRORS = {
    "token_expired",
    "token_revoked",
    "token_invalid",
    "bed_instance_mismatch",
    "garbled",
}


def _bed_auth_args(args: argparse.Namespace) -> argparse.Namespace:
    """The bed endpoint, from empyre's --bed-* flags, in the shape bed's login reads."""
    return argparse.Namespace(
        bed_host=getattr(args, "bed_host", "localhost"),
        bed_port=int(getattr(args, "bed_port", 8765)),
        bed_path=getattr(args, "bed_path", "/"),
        bed_call_timeout=float(getattr(args, "bed_call_timeout", 5.0)),
        bed_probe_timeout=float(getattr(args, "bed_probe_timeout", 0.25)),
        debug=bool(getattr(args, "debug", False)),
    )


def _bed_authenticate(bed_args: argparse.Namespace) -> tuple[str, str, str]:
    """bed's shared prompt and login. Returns (status, token, moniker): status is "ok" or bed's refusal code."""
    import bed.tools.authenticate as bed_authenticate

    return bed_authenticate.authenticate_status(
        directory=bed_authenticate.token_directory(bed_args),
        title="empyre auth",
        store_token=True,
    )


def _wire_reconnect_client(bed_args: argparse.Namespace):
    """bed's auth client for the running bed, the same one bed's own login uses."""
    from bed.client.authservice import BedAuthServiceClient
    from bed.client.singleton import get_bed_connection

    return BedAuthServiceClient(get_bed_connection(bed_args))


def _check_stored_session(bed_args: argparse.Namespace) -> tuple[str | None, str | None]:
    """Ask bed whether this terminal's stored token is still good.

    Returns (moniker, None) when bed accepts it, (None, "unavailable") when bed cannot be reached, and (None, None) when
    there is nothing usable to reuse or bed refused the token. Only the last case leads to the password prompt.
    """
    import asyncio

    import bed.tools.authenticate as bed_authenticate

    # An installed bed may predate stored_session_token. Without it there is nothing to reuse: prompt as before.
    lookup = getattr(bed_authenticate, "stored_session_token", None)
    if lookup is None:
        return None, None
    stored = lookup(directory=bed_authenticate.token_directory(bed_args))
    if stored is None:
        return None, None
    _moniker, token = stored
    reply = asyncio.run(_wire_reconnect_client(bed_args).reconnect(token))
    if reply.get("ok"):
        return str(reply.get("moniker") or _moniker), None
    if reply.get("code") == "bed_unavailable":
        return None, "unavailable"
    return None, None


def authenticate(args: argparse.Namespace) -> str | None:
    """Sign the member in and set it for the run. Returns the moniker, or None.

    A stored token that bed still accepts signs in with no prompt. Otherwise bed's prompt runs. None is returned when
    bed refused the sign-in (the bed status code is shown) or bed could not be reached (bed_unavailable); the game does
    not start in either case.
    """
    from bed.client.exceptions import BedUnavailable

    bed_args = _bed_auth_args(args)
    try:
        moniker, outage = _check_stored_session(bed_args)
    except BedUnavailable as exc:
        io.echo(f"empyre: bed unavailable: {exc}", level="error")
        return None
    if outage == "unavailable":
        io.echo("empyre: bed unavailable", level="error")
        return None
    if moniker is not None:
        member_lib.set_current_moniker(moniker)
        return moniker

    try:
        status, token, moniker = _bed_authenticate(bed_args)
    except BedUnavailable as exc:
        io.echo(f"empyre: bed unavailable: {exc}", level="error")
        return None
    if status != "ok" or not token or not moniker:
        io.echo(f"empyre: sign-in refused ({status})", level="error")
        return None
    member_lib.set_current_moniker(moniker)
    return moniker
