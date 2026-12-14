"""Install step: create empyre's message identity (empyre:message) on the install's conn. Idempotent.

The news feed sends as this identity and its rate-limit row references it, so it is created before the bank steps. A
rerun finds it and changes nothing. The write is bbsengine6's (member.lib.ensure_app_identity); this step only runs it on
the install's session.
"""

import argparse

from bbsengine6 import io

from empyre.identity import ensure_empyre_identity


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("identity needs conn= (the install's session)")
    moniker = ensure_empyre_identity(args, conn=conn)
    io.echo(f"empyre --install: message identity {moniker} ready", level="ok")
    return True
