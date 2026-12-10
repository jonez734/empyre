#!/usr/bin/env bash
# reset-all-seed.sh: reset shop, bank, casino and empyre to their seed values on a zoid6 database.
#
# Keeps engine (members) and bed. Drops shop, empyre, casino and bank, then recreates them in install order:
#   checkbank (bank schema and shop objects), zoid6 --install (the pool and the empyre and casino allocations),
#   empyre --install, casino --install.
#
# Dry run by default: it takes a backup and reports the counts. Nothing is dropped until --execute AND
# RESET_ALL_REVIEWED=1 are both given. Run as the zoid6 role (a superuser). The install steps must run as zoid6 too:
# zoid6 --install is gated on the connecting role, and this script does not run it for you.
#
#   scripts/reset-all-seed.sh -d zoid6test                                  dry run
#   RESET_ALL_REVIEWED=1 scripts/reset-all-seed.sh -d zoid6test --execute   apply
set -euo pipefail

DB=zoid6
EXECUTE=0
while [ $# -gt 0 ]; do
  case "$1" in
    -d) DB="$2"; shift ;;
    --execute) EXECUTE=1 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

HERE="$(cd "$(dirname "$0")/.." && pwd)"
BBS="$HERE/../bbsengine6/py/src"
BED="$HERE/../bed/src"
ZOID="$HERE/../zoid6/src"
PY="$HERE/.venv/bin/python"
export PYTHONPATH="$HERE/src:$BBS:$BED:$ZOID"

SUPER=$(psql -d "$DB" -Atc "select rolsuper from pg_roles where rolname = current_user")
if [ "$SUPER" != "t" ]; then
  echo "refused: $(psql -d "$DB" -Atc 'select current_user') is not a superuser." >&2
  exit 1
fi

mkdir -p "$HERE/backups"
BACKUP="$HERE/backups/${DB}-reset-all-$(date +%Y%m%d-%H%M%S).sql"
pg_dump -d "$DB" -n bank -n empyre -n shop -n casino -n engine -n bed -f "$BACKUP"
echo "backup written: $BACKUP"

echo "--- what this would change"
psql -d "$DB" -Atc "select 'members kept', count(*) from engine.__member
  union all select 'bank accounts (dropped)', count(*) from bank.__account
  union all select 'empyre players (dropped)', case when to_regclass('empyre.__player') is null then 0 else (select count(*) from empyre.__player) end
  union all select 'casino players (dropped)', case when to_regclass('casino.__player') is null then 0 else (select count(*) from casino.__player) end"

if [ "$EXECUTE" -ne 1 ]; then
  echo "dry run: nothing changed. Review the backup and the counts, then rerun with --execute."
  exit 0
fi
if [ "${RESET_ALL_REVIEWED:-0}" != "1" ]; then
  echo "refused: review this script, then set RESET_ALL_REVIEWED=1." >&2
  exit 1
fi

psql -d "$DB" -v ON_ERROR_STOP=1 -c "BEGIN" -c "DROP SCHEMA IF EXISTS shop CASCADE" -c "DROP SCHEMA IF EXISTS empyre CASCADE" \
  -c "DROP SCHEMA IF EXISTS casino CASCADE" -c "DROP SCHEMA IF EXISTS bank CASCADE" -c "COMMIT"
echo "dropped shop, empyre, casino, bank. engine and bed are untouched."

# Recreate and seed, in install order. checkbank needs a connection, so it runs through Python.
"$PY" - "$DB" <<'PYEOF'
import argparse, getpass, sys
from bbsengine6 import database
from bbsengine6.backend import checkbank
p = argparse.ArgumentParser()
database.buildargdatabasegroup(p, {"databasename": sys.argv[1], "databasehost": "/var/run/postgresql", "databaseport": 5432,
                                   "databaseuser": getpass.getuser(), "databasepassword": None})
args = p.parse_args([])
with database.connect(args) as conn:
    ok = checkbank.main(args, conn=conn)
    conn.commit()
sys.exit(0 if ok is True else 1)
PYEOF
echo "checkbank: ok"

echo "Next, as the zoid6 role, in this order:"
echo "  zoid6 --install --databasename=$DB"
echo "  empyre --install --databasename=$DB"
echo "  casino --install --databasename=$DB"
echo "Then verify the balances against the seed values."
