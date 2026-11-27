"""The owner gate: schema ``empyre`` must be owned by ``zoid6`` before any object is created or granted.

The SECURITY DEFINER helper ``public.manage_schema_priv`` is owned by ``zoid6``, and a NOSUPERUSER owner can grant only
on objects it owns. So the schema is created ``AUTHORIZATION zoid6`` on a fresh install, reassigned when another role
owns it, and left alone when it is already right. Idempotent. As casino's gate does, it also refuses when one of the
SECURITY DEFINER helpers is owned by a role outside the allow-list.
"""

from bbsengine6 import database, io

SCHEMA_NAME = "empyre"
TARGET_ROLE = "zoid6"
ACCEPTABLE_HELPER_OWNERS = ("zoid6", "postgres")
HELPERS = (
    "public.manage_schema_priv",
    "public.manage_database_priv",
    "public.manage_role_privs",
    "public.manage_secondary_role",
    "public.get_role_privs",
)


def _run_sql(conn, stmt: str) -> None:
    with conn.cursor() as cur:
        cur.execute(stmt)


def _schema_owner(conn) -> str | None:
    with conn.cursor() as cur:
        cur.execute(
            "select pg_get_userbyid(nspowner) from pg_namespace where nspname = %s", (SCHEMA_NAME,)
        )
        row = cur.fetchone()
    return row[0] if row else None


def _helper_owners(conn) -> dict:
    """The owner of each SECURITY DEFINER helper, looked up by schema and name (no argument list needed)."""
    owners = {}
    with conn.cursor() as cur:
        for qualified in HELPERS:
            schema, name = qualified.split(".", 1)
            cur.execute(
                "select pg_get_userbyid(p.proowner) from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
                "where n.nspname = %s and p.proname = %s",
                (schema, name),
            )
            row = cur.fetchone()
            owners[qualified] = row[0] if row else None
    return owners


def main(args, **kwargs) -> bool:
    conn = kwargs.get("conn")
    io.echo(f"{{var:labelcolor}}owner gate {{var:valuecolor}}{SCHEMA_NAME}{{var:labelcolor}}: ", end="")

    for name, owner in _helper_owners(conn).items():
        if owner not in ACCEPTABLE_HELPER_OWNERS:
            io.echo(f"fail: {name} is owned by {owner}", level="error")
            return False

    if database.schemaexists(args, SCHEMA_NAME, conn=conn) is False:
        _run_sql(conn, f"CREATE SCHEMA {SCHEMA_NAME} AUTHORIZATION {TARGET_ROLE}")
        io.echo("created ", end="")
    elif _schema_owner(conn) != TARGET_ROLE:
        _run_sql(conn, f"ALTER SCHEMA {SCHEMA_NAME} OWNER TO {TARGET_ROLE}")
        io.echo("reassigned ", end="")
    io.echo("ok", level="ok")
    return True
