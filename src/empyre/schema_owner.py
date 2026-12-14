"""Read-only owner checks for empyre's schema and its SECURITY DEFINER helpers. Changes nothing.

The verify (empyre.startup.main) and the install's schema step both need to know who owns the empyre schema and each
helper. This module is their shared, neutral home: it imports neither startup nor install, so neither depends on the
other. The schema step owns the writes (create and reassign); see empyre.install.schema.
"""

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


def schema_owner(conn) -> str | None:
    """The role that owns the empyre schema, or None when the schema does not exist."""
    with conn.cursor() as cur:
        cur.execute(
            "select pg_get_userbyid(nspowner) from pg_namespace where nspname = %s", (SCHEMA_NAME,)
        )
        row = cur.fetchone()
    return row[0] if row else None


def helper_owners(conn) -> dict:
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
