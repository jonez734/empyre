"""The install's schema step: import empyre's objects, set the member flag, re-apply the views, and hand them to zoid6.

Runs as the runmodule step "install.startup" on the install's connection. It creates no shop rows: the town shops are
the iron_works and market install steps, so each shop record is written once, by the step that owns it.

The class list, the helpers and the verify stay in empyre/startup/main.py, so the install and the read-only verify read one
list (CLASSES) and one set of checks.
"""

import argparse

from bbsengine6 import io

from ..startup.main import (
    CLASSES,
    _grant_roles,
    _import_class,
    _move_to_owner,
    _reapply_views,
)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def main(args: argparse.Namespace, **kwargs) -> bool:
    """Import every class, then set the member flag, re-apply the views, and move the objects to zoid6."""
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("startup.install needs conn= (the install's session)")
    for cls, sqlfile in CLASSES:
        io.echo(f"{{var:labelcolor}}class {{var:valuecolor}}{cls}{{var:labelcolor}}: ", end="")
        if _import_class(args, conn, cls, sqlfile) is False:
            io.echo("fail", level="error")
            return False
        io.echo("ok", level="ok")
    # The EMPYRE member flag: default false, so no member has game access until a sysop sets it. on conflict makes a
    # rerun safe.
    with conn.cursor() as cur:
        cur.execute(
            "insert into engine.member_flag(name, defaultvalue, description) "
            "values ('EMPYRE', 'f', 'Empyre Player') on conflict (name) do nothing"
        )
    if _reapply_views(args, conn) is False:
        return False
    if _move_to_owner(conn) is False:
        return False
    return _grant_roles(args, conn)
