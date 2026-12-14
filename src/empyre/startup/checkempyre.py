"""The owner gate: schema ``empyre`` must be owned by ``zoid6`` before any object is created or granted.

The schema is created ``AUTHORIZATION zoid6`` on a fresh install, reassigned when another role owns it, and left alone
when it is already right. Idempotent. It refuses when a SECURITY DEFINER helper is owned outside the allow-list. The
read-only checks come from empyre.schema_owner, which the verify also uses, so the two always agree.
"""

import argparse

from bbsengine6 import database, io

from empyre.schema_owner import (  # noqa: F401  (re-exported: the gate's checks)
    ACCEPTABLE_HELPER_OWNERS,
    HELPERS,
    SCHEMA_NAME,
    TARGET_ROLE,
    helper_owners,
    schema_owner,
)


def _run_sql(conn, stmt: str) -> None:
    with conn.cursor() as cur:
        cur.execute(stmt)


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def main(args: argparse.Namespace, **kwargs) -> bool:
    conn = kwargs.get("conn")
    io.echo(f"{{var:labelcolor}}owner gate {{var:valuecolor}}{SCHEMA_NAME}{{var:labelcolor}}: ", end="")

    for name, owner in helper_owners(conn).items():
        if owner not in ACCEPTABLE_HELPER_OWNERS:
            io.echo(f"fail: {name} is owned by {owner}", level="error")
            return False

    if database.schemaexists(args, SCHEMA_NAME, conn=conn) is False:
        _run_sql(conn, f"CREATE SCHEMA {SCHEMA_NAME} AUTHORIZATION {TARGET_ROLE}")
        io.echo("created ", end="")
    elif schema_owner(conn) != TARGET_ROLE:
        _run_sql(conn, f"ALTER SCHEMA {SCHEMA_NAME} OWNER TO {TARGET_ROLE}")
        io.echo("reassigned ", end="")
    io.echo("ok", level="ok")
    return True
