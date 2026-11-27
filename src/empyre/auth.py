"""Sign the member in through bed, as casino does, and set that member for the run.

bed owns the login and the session: bed's shared prompt checks the password with the running bed, and the token it
stores lets a later run skip the prompt. empyre does not check passwords and does not start a bbsengine6 session.
"""

from __future__ import annotations

import argparse

from bbsengine6 import io
from bbsengine6.member import lib as member_lib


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


def _bed_authenticate(bed_args: argparse.Namespace) -> tuple[str, str]:
    """bed's shared prompt and login. Returns (moniker, token); token is "" on refusal."""
    import bed.tools.authenticate as bed_authenticate

    return bed_authenticate.authenticate(
        directory=bed_authenticate.token_directory(bed_args),
        title="empyre auth",
        store_token=True,
    )


def authenticate(args: argparse.Namespace) -> str | None:
    """Sign the member in and set it for the run. Returns the moniker, or None (refused, or bed unreachable)."""
    bed_args = _bed_auth_args(args)
    try:
        moniker, token = _bed_authenticate(bed_args)
    except (ConnectionError, TimeoutError, OSError) as exc:
        io.echo(f"empyre: bed_unavailable: {exc}", level="error")
        return None
    if not token or not moniker:
        return None
    member_lib.set_current_moniker(moniker)
    return moniker
