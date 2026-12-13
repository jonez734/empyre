"""empyre's database objects: the install (superuser, run once) and the read-only verify (run on every start).

install_objects() imports the classes and moves them to zoid6, stopping at the first failure, as casino does.
verify() changes nothing: it names every missing item and returns True only when none is missing.
"""

import argparse

from bbsengine6 import database, io

from . import checkempyre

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
    ("empyre.__building", "__building.sql"),
    ("empyre.building", "building.sql"),
)
# Every class verify() requires. The views and base tables both count.
REQUIRED = tuple(c for c, _ in CLASSES)
GRANTS = (
    ("usage", "web"), ("usage", "term"), ("usage", "sysop"),
)


def init(args: argparse.Namespace, **kwargs) -> bool | None:
    from empyre.combat import presence as _battle_presence

    _battle_presence.register_handlers()

    from empyre import global_channel as _global_channel

    _global_channel.register(args, **kwargs)

    io.register_emojis(
        {
            "dragon": "\U0001f409",  # 🐉
            "tree": "\U0001f333",  # 🌳
            "wood": "\U0001fab5",  # 🪵
            "cityscape": "\U0001f3d9",  # 🏙
            "desert": "\U0001f3dc",  # 🏜
            "farmer": "\U0001f9d1",  # 👤
            "hammer": "\U0001f528",  # 🔨
        }
    )
    return True


def access(args, op, **kwargs):
    return True


def buildargs(args, **kwargs):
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


# Views re-applied on every install, so a changed view reaches an existing database. The class step skips a class that
# already exists, so without this a view file that changed never ran on a live database. Each file must be
# "create or replace view", which only appends columns and so is safe to re-run.
REAPPLY_VIEWS = [
    ("empyre.building", "building.sql"),
]


def _reapply_views(args, conn) -> bool:
    for cls, sqlfile in REAPPLY_VIEWS:
        io.echo(f"{{var:labelcolor}}view {{var:valuecolor}}{cls}{{var:labelcolor}} (reapplied): ", end="")
        if database.importsql(args, sqlfile, conn=conn, package="empyre.sql") is False:
            io.echo("fail", level="error")
            return False
        io.echo("ok", level="ok")
    return True


def install_objects(args, **kwargs) -> bool:
    """Import every class, then move the objects to zoid6. Stops at the first failing class."""
    conn = kwargs.get("conn")
    if conn is None:
        io.echo("install_objects: a connection is required (conn=)", level="error")
        return False
    for cls, sqlfile in CLASSES:
        io.echo(f"{{var:labelcolor}}class {{var:valuecolor}}{cls}{{var:labelcolor}}: ", end="")
        if _import_class(args, conn, cls, sqlfile) is False:
            io.echo("fail", level="error")
            return False
        io.echo("ok", level="ok")
    # The EMPYRE member flag: default false, so no member has game access until a sysop sets it. on conflict makes
    # re-running the install safe.
    with conn.cursor() as cur:
        cur.execute(
            "insert into engine.member_flag(name, defaultvalue, description) "
            "values ('EMPYRE', 'f', 'Empyre Player') on conflict (name) do nothing"
        )
    # The shop records: verify requires them, so they are created here, with the classes they sit in.
    if ensure_shop_record(conn, IRON_WORKS_SHOP, "town", "ironworks_bank", "ironworks.main") is False:
        return False
    # The market trades through the barbarians' counterparty account, as market/seed.py does (MARKET_ACCOUNT).
    if ensure_shop_record(conn, MARKET_SHOP, "town", "barbarians_bank", "market.main") is False:
        return False
    if _reapply_views(args, conn) is False:
        return False
    if _move_to_owner(conn) is False:
        return False
    return _grant_roles(args, conn)


IRON_WORKS_SHOP = "ironworks"
MARKET_SHOP = "market"


def ensure_shop_record(conn, moniker: str, location: str, bankaccount: str, modulepath: str) -> bool:
    """Create one shop's records if they are missing: its bank account, the shared shop record (shop.__shop, which
    holds the owner), and the empyre town row (empyre.__shop, which references shop.__shop). Open, no owner.
    A rerun finds them and changes nothing. Called once per shop: ironworks and market."""
    from bbsengine6.shop import lib as shop_lib

    with conn.cursor() as cur:
        # The account first: the shared record references it. Zero balance; the shop is funded elsewhere.
        cur.execute(
            "insert into bank.__account (moniker, balance, currency) values (%s, 0, 'coins') on conflict (moniker) do nothing",
            (bankaccount,),
        )
    # The shared shop record is bbsengine6's: the generic ensure_shop writes it, for any shop.
    shop_lib.ensure_shop(conn, moniker, bankaccount, modulepath)
    with conn.cursor() as cur:
        # empyre's own town row, which references the shared record just written.
        cur.execute(
            "insert into empyre.__shop (moniker, location, datecreated) values (%s, %s, now()) on conflict (moniker) do nothing",
            (moniker, location),
        )
    # Commit before the install opens another connection (fund_app does), which would otherwise wait on it.
    conn.commit()
    return True


def _relation_owners(conn) -> dict:
    """Owner of each empyre table, view and sequence. Read-only."""
    with conn.cursor() as cur:
        cur.execute(
            "select c.relname, pg_get_userbyid(c.relowner) from pg_class c "
            "join pg_namespace n on n.oid = c.relnamespace "
            "where n.nspname = %s and c.relkind in ('r','v','S','p','m')",
            (SCHEMA,),
        )
        return {name: owner for name, owner in cur.fetchall()}


def _missing_items(args, conn) -> list:
    """Each item that is not as required. Empty when the install is complete. Changes nothing."""
    missing = []
    if database.schemaexists(args, SCHEMA, conn=conn) is False:
        return [f"schema {SCHEMA} is missing"]
    if checkempyre._schema_owner(conn) != OWNER:
        missing.append(f"schema {SCHEMA} is not owned by {OWNER}")
    for cls in REQUIRED:
        if database.classexists(args, cls, conn=conn) is False:
            missing.append(f"class {cls} is missing")
    for name, owner in sorted(_relation_owners(conn).items()):
        if owner != OWNER:
            missing.append(f"{SCHEMA}.{name} is owned by {owner}, not {OWNER}")
    if not _shop_record_exists(conn, "ironworks"):
        missing.append("shop record ironworks is missing from empyre.__shop (run empyre --install)")
    if not _shop_record_exists(conn, "market"):
        missing.append("shop record market is missing from empyre.__shop (run emppyre --install)")
    missing.extend(_shop_objects_missing(conn))
    missing.extend(_shared_shop_missing(conn))
    missing.extend(_ledger_missing(conn))
    missing.extend(_currency_missing(conn))
    return missing


SHOP_OBJECTS = (
    ("shop", "__shop"), ("shop", "shop"),
    ("shop", "__shop_item"), ("shop", "shop_item"),
    ("shop", "__shop_storage"), ("shop", "shop_storage"),
)


def _shared_shop_missing(conn) -> list:
    """The shared shop record (shop.__shop) for ironworks: present, and naming a bank account. Read-only."""
    with conn.cursor() as cur:
        cur.execute("select moniker, bankaccount from shop.__shop where moniker = %s", ("ironworks",))
        row = cur.fetchone()
    if row is None:
        return ["shop record ironworks is missing from shop.__shop (run empyre --install)"]
    bank = row["bankaccount"] if isinstance(row, dict) else row[1]
    if bank is None:
        return ["shop record ironworks has no bank account (run empyre --install)"]
    return []


def _ledger_missing(conn) -> list:
    """The ledger records the shop that produced each row: bank.__transaction.shopmoniker. Read-only."""
    with conn.cursor() as cur:
        cur.execute("select column_name from information_schema.columns "
                    "where table_schema = 'bank' and table_name = '__transaction' and column_name = 'shopmoniker'")
        if cur.fetchone() is None:
            return ["bank.__transaction.shopmoniker is missing (apply the shop ledger change)"]
    return []


def _currency_missing(conn) -> list:
    """empyre's accounts are coins: the shop, barbarian, and empyre player accounts not shared with casino. Read-only."""
    with conn.cursor() as cur:
        cur.execute("select a.moniker, a.currency from bank.__account a "
                    "where a.moniker in ('empyre_bank', 'ironworks_bank', 'barbarians_bank') "
                    "and a.currency <> 'coins'")
        rows = cur.fetchall()
    return [f"account {(r['moniker'] if isinstance(r, dict) else r[0])} is not coins (run empyre --install)"
            for r in rows]


def _shop_objects_missing(conn) -> list:
    """The shop tables and views exist. Read-only."""
    with conn.cursor() as cur:
        cur.execute("select table_schema, table_name from information_schema.tables where table_schema in ('shop', 'empyre')")
        present = {(r["table_schema"], r["table_name"]) if isinstance(r, dict) else (r[0], r[1]) for r in cur.fetchall()}
    return [f"{schema}.{name} is missing" for schema, name in SHOP_OBJECTS if (schema, name) not in present]


def _shop_record_exists(conn, moniker: str) -> bool:
    """True when the shop record exists. Read-only."""
    with conn.cursor() as cur:
        cur.execute("select moniker from empyre.__shop where moniker = %s", (moniker,))
        return cur.fetchone() is not None


def main(args, **kwargs) -> bool:
    """Read-only check: prints each missing item and returns True only when none is missing. Changes nothing.

    Uses the connection runmodule passes in (kwargs["conn"]) so the check sees the same session as the caller. It
    opens its own session only when none is given, so it can also run standalone.
    """
    conn = kwargs.get("conn")
    if conn is not None:
        missing = _missing_items(args, conn)
    else:
        with database.context_pool(args, dbname=args.databasename) as _pool, database.connect(args, pool=_pool) as _conn:
            missing = _missing_items(args, _conn)
    for item in missing:
        io.echo(f"missing: {item}", level="error")
    return not missing
