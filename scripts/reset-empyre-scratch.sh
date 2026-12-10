#!/usr/bin/env bash
# reset-empyre-scratch.sh: start empyre from scratch on a zoid6 database.
#
# Drops the empyre and shop schemas, removes the sawmill and the shop-tagged ledger rows, and puts the pool and shop balances
# back to a known state. Players start empty. Afterwards, `empyre --install` recreates everything and re-seeds the Iron Works,
# the market, the sawmill and the shop floats (1,000 each from empyre_bank).
#
# Dry run by default: it takes a backup and reports what would change. Nothing else runs until --execute AND
# RESET_BALANCES_REVIEWED=1 are both given. Run as zoid6 or another superuser. Do not run it as opencode.
#
#   scripts/reset-empyre-scratch.sh -d zoid6                          dry run
#   RESET_BALANCES_REVIEWED=1 scripts/reset-empyre-scratch.sh -d zoid6 --execute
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

SUPER=$(psql -d "$DB" -Atc "select rolsuper from pg_roles where rolname = current_user")
if [ "$SUPER" != "t" ]; then
  echo "refused: $(psql -d "$DB" -Atc 'select current_user') is not a superuser. zoid6 owns empyre and shop." >&2
  exit 1
fi

STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP="backups/${DB}-empyre-reset-${STAMP}.sql"
mkdir -p backups
pg_dump -d "$DB" -n empyre -n shop -n bank -f "$BACKUP"
echo "backup written: $BACKUP"

echo "--- what this would change"
psql -d "$DB" -Atc "select 'sawmill account', balance from bank.__account where moniker = 'sawmill_mainland_1'
  union all select 'building_seed rows', count(*) from bank.__transaction where transactiontype = 'building_seed'
  union all select 'shop-tagged rows', count(*) from bank.__transaction where shopmoniker is not null
  union all select 'empyre players (dropped)', case when to_regclass('empyre.__player') is null then 0 else (select count(*) from empyre.__player) end"

if [ "$EXECUTE" -ne 1 ]; then
  echo "dry run: nothing changed. Review the backup and the counts, then rerun with --execute."
  exit 0
fi
if [ "${RESET_BALANCES_REVIEWED:-0}" != "1" ]; then
  echo "refused: review the balance block in this script, then set RESET_BALANCES_REVIEWED=1." >&2
  exit 1
fi

psql -d "$DB" -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;

-- 1. Put back the pool debits the seed and float rows made.
--    building_seed: zoid6_bank paid credits for the sawmill. shop_float: empyre_bank paid each shop's float.
UPDATE bank.__account SET balance = balance + (
    SELECT coalesce(sum(t.amount), 0) FROM bank.__transaction t
    WHERE t.accountid = bank.__account.id AND t.transactiontype = 'building_seed'
) WHERE moniker = 'zoid6_bank';

UPDATE bank.__account SET balance = balance + (
    SELECT coalesce(sum(t.amount), 0) FROM bank.__transaction t
    WHERE t.accountid = bank.__account.id AND t.transactiontype = 'shop_float'
) WHERE moniker = 'empyre_bank';

-- 2. Shop accounts start at zero. The floats are re-seeded from empyre_bank by the install.
UPDATE bank.__account SET balance = 0 WHERE moniker IN ('ironworks_bank', 'barbarians_bank');

-- 3. Remove the sawmill and every ledger row tagged to a shop or created by a seed or float.
DELETE FROM bank.__transaction
  WHERE transactiontype IN ('building_seed', 'shop_float') OR shopmoniker IS NOT NULL;
DELETE FROM bank.__transaction
  WHERE accountid IN (SELECT id FROM bank.__account WHERE moniker = 'sawmill_mainland_1');

-- 4. Drop the schemas. Players are dropped with empyre, which is the decision to start empty. empyre.__building references the
--    sawmill's account, so the schemas go before the account is deleted.
DROP SCHEMA IF EXISTS shop CASCADE;
DROP SCHEMA IF EXISTS empyre CASCADE;

-- 5. Now the sawmill's account can go (nothing references it).
DELETE FROM bank.__account WHERE moniker = 'sawmill_mainland_1';

COMMIT;
SQL

echo "dropped empyre and shop, and reset the balances."
echo "Next: recreate the bank shop objects (checkbank), then, as jam: empyre --install, then empyre --startup."
