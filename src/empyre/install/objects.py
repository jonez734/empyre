"""Install step: import empyre's objects into zoid6, set the member flag, re-apply the views, and grant the roles.

This is the schema work of the install. It runs as the runmodule step "objects" on the install's connection. It creates
no shop rows: the town shops are the ironworks and market steps, so each shop record is written once, by its owner.

CLASSES is the one copy of the object list. The read-only verify (empyre.startup.main) reads it from here, through the
install package, so the list that is installed and the list that is checked can never drift apart.
"""

import argparse

from bbsengine6 import database, io

SCHEMA = "empyre"
OWNER = "zoid6"

# (class, sql file). Order matters: the views depend on the base tables.
CLASSES = (
    ("empyre.__player", "__player.sql"),
    ("empyre.__island", "__island.sql"),
    ("empyre.__fort", "__fort.sql"),
    ("empyre.__ship", "__ship.sql"),
    ("empyre.__colony", "__colony.sql"),
    ("empyre.__newsentry", "__newsentry.sql"),
    ("empyre.__mercs", "__mercs.sql"),
    ("empyre.__history", "__history.sql"),
    ("empyre.__building", "__building.sql"),
    ("empyre.__shop", "__shop.sql"),
    ("empyre.player", "player.sql"),
    ("empyre.island", "island.sql"),
    ("empyre.fort", "fort.sql"),
    ("empyre.colony", "colony.sql"),
    ("empyre.newsentry", "newsentry.sql"),
    ("empyre.ship", "ship.sql"),
    ("empyre.mercs", "mercs.sql"),
    ("empyre.history", "history.sql"),
    ("empyre.history_turn", "history.sql"),
    ("empyre.shop", "shop.sql"),
    ("empyre.building", "building.sql"),
)

# Every class the verify requires. The views and base tables both count.
REQUIRED = tuple(c for c, _ in CLASSES)

GRANTS = (
    ("usage", "web"), ("usage", "term"), ("usage", "sysop"),
)

# Views re-applied on every install, so a changed view reaches an existing database. The class step skips a class that
# already exists, so without this a view file that changed never ran on a live database. Each file must be
# "create or replace view", which only appends columns and so is safe to re-run.
REAPPLY_VIEWS = [
    ("empyre.building", "building.sql"),
    ("empyre.shop", "shop.sql"),
]


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    return True


def access(args: argparse.Namespace, op: str, **kwargs) -> bool | None:
    return op == "run"


def buildargs(args: argparse.Namespace, **kwargs) -> argparse.ArgumentParser | None:
    return None


def _import_class(args, conn, cls: str, sqlfile) -> bool:
    """Create ``cls`` from its sql file if it is absent. An existing class is left as it is."""
    if database.classexists(args, cls, conn=conn):
        return True
    if sqlfile is None:
        # Views come from the file that defines them, so a view without its own file is a packaging error.
        io.echo(f"class {cls}: no sql file", level="error")
        return False
    return database.importsql(args, sqlfile, conn=conn, package="empyre.sql") is not False


def _owned_relations(conn) -> list:
    """(name, kind) for every empyre table, view and sequence the owner pass moves.

    A sequence owned by a column (a serial or bigserial) is left out: ALTER SEQUENCE ... OWNER refuses it, and
    moving the table moves the sequence with it.
    """
    with conn.cursor() as cur:
        cur.execute(
            "select c.relname, c.relkind from pg_class c join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = %s and c.relkind in ('r','v','S','p','m') "
            "and not (c.relkind = 'S' and exists (select 1 from pg_depend d where d.objid = c.oid "
            "and d.classid = 'pg_class'::regclass and d.deptype = 'a'))",
            (SCHEMA,),
        )
        return cur.fetchall()


def _move_to_owner(conn) -> bool:
    """Reassign every empyre table, view and independent sequence to zoid6, so the service owns what was created."""
    kinds = {"r": "TABLE", "p": "TABLE", "v": "VIEW", "m": "MATERIALIZED VIEW", "S": "SEQUENCE"}
    with conn.cursor() as cur:
        for name, kind in _owned_relations(conn):
            cur.execute(f"ALTER {kinds[kind]} {SCHEMA}.{name} OWNER TO {OWNER}")
    return True


def _grant_roles(args, conn) -> bool:
    for priv, role in GRANTS:
        if database.manage_schema_priv(args, "grant", priv, SCHEMA, role, conn=conn) is False:
            return False
    return database.manage_schema_priv(args, "grant", "create", SCHEMA, "sysop", conn=conn) is not False


def _reapply_views(args, conn) -> bool:
    for cls, sqlfile in REAPPLY_VIEWS:
        io.echo(f"{{var:labelcolor}}view {{var:valuecolor}}{cls}{{var:labelcolor}} (reapplied): ", end="")
        if database.importsql(args, sqlfile, conn=conn, package="empyre.sql") is False:
            io.echo("fail", level="error")
            return False
        io.echo("ok", level="ok")
    return True


def main(args: argparse.Namespace, **kwargs) -> bool:
    """Import every class, set the member flag, re-apply the views, move the objects to zoid6, and grant the roles."""
    conn = kwargs.get("conn")
    if conn is None:
        raise ValueError("objects needs conn= (the install's session)")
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
