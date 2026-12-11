#!/usr/bin/env bash
# reset-all-seed.sh: drop shop, bank, casino and empyre, so the installs bring them back to their seed values.
#
# This script only drops. Everything else is the installs' job:
#   zoid6 --install                 issues the zoid6_bank pool (run first; empyre --install refuses without it)
#   empyre --install                creates the bank and shop objects (checkbank), the empyre objects, and seeds
#                                   empyre_bank, the Iron Works, the market, the sawmill and the shop floats
#   casino --install                creates the casino objects and funds casino_bank
# Keeps engine (members) and bed.
#
# Dry run by default: it takes a backup and reports the counts. It drops nothing until --execute AND
# RESET_ALL_REVIEWED=1 are both given. Run as the zoid6 role (a superuser).
#
#   scripts/reset-all-seed.sh -d zoid6test                                  dry run
#   RESET_ALL_REVIEWED=1 scripts/reset-all-seed.sh -d zoid6test --execute   drop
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

SUPER=$(psql -d "$DB" -Atc "select rolsuper from pg_roles where rolname = current_user")
if [ "$SUPER" != "t" ]; then
  echo "refused: $(psql -d "$DB" -Atc 'select current_user') is not a superuser." >&2
  exit 1
fi

mkdir -p "$HERE/backups"
BACKUP="$HERE/backups/${DB}-reset-all-$(date +%Y%m%d-%H%M%S).sql"
pg_dump -d "$DB" -n bank -n empyre -n shop -n casino -n engine -n bed -f "$BACKUP"
echo "backup written: $BACKUP"

echo "--- what this would drop"
psql -d "$DB" -Atc "select 'bank accounts', count(*) from bank.__account
  union all select 'empyre players', case when to_regclass('empyre.__player') is null then 0 else (select count(*) from empyre.__player) end
  union all select 'casino players', case when to_regclass('casino.__player') is null then 0 else (select count(*) from casino.__player) end
  union all select 'members kept', count(*) from engine.__member"

if [ "$EXECUTE" -ne 1 ]; then
  echo "dry run: nothing dropped. Review the backup and counts, then rerun with --execute."
  exit 0
fi
if [ "${RESET_ALL_REVIEWED:-0}" != "1" ]; then
  echo "refused: review this script, then set RESET_ALL_REVIEWED=1." >&2
  exit 1
fi

psql -d "$DB" -v ON_ERROR_STOP=1 -c "BEGIN" -c "DROP SCHEMA IF EXISTS shop CASCADE" -c "DROP SCHEMA IF EXISTS empyre CASCADE" \
  -c "DROP SCHEMA IF EXISTS casino CASCADE" -c "DROP SCHEMA IF EXISTS bank CASCADE" -c "COMMIT"
echo "dropped shop, empyre, casino, bank. engine and bed are untouched."
echo "Next, as zoid6: zoid6 --install, then empyre --install, then casino --install (all with --databasename=$DB)."
