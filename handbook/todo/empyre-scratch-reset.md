# Start empyre from scratch (reset script)

Status: script fixed and rehearsed on zoid6test. Live run needs jam (or another superuser).

## Script

`scripts/reset-empyre-scratch.sh`. Dry run by default; `--execute` plus `RESET_BALANCES_REVIEWED=1` to apply. Refuses a
non-superuser before any change.

## Fixes made after the first live attempt failed

- `DROP SCHEMA` for `shop` and `empyre` is `IF EXISTS`, so a rerun does not fail on a missing schema.
- The schemas are dropped before the sawmill account is deleted. `empyre.__building` references the account, so the old order
  was refused by the foreign key and the reset never completed.
- The report counts `empyre.__player` only if the table exists.

## Order to run (as jam or another superuser, on zoid6)

1. Back up: `pg_dump -d zoid6 -n empyre -n shop -n bank -f backups/zoid6-empyre-reset-pre.sql`
2. Dry run: `scripts/reset-empyre-scratch.sh -d zoid6`, and check the counts.
3. Execute: `RESET_BALANCES_REVIEWED=1 scripts/reset-empyre-scratch.sh -d zoid6 --execute`
4. Recreate the bank shop objects with bbsengine6's loader (`checkbank`, with a connection). This recreates the `shop` schema
   and its six objects.
5. Install as jam: `empyre --install --databasename=zoid6`, then `empyre --startup --databasename=zoid6`.
6. Verify: `sawmill_mainland_1` 9,999; `ironworks_bank` and `barbarians_bank` 1,000; one `empyre.__building` row; two `shop_float`.

## Rehearsal (zoid6test, done)

- Reset completes; a second run is a no-op.
- `checkbank` recreates the six shop objects.
- `checkempyre`, the class step and all four seeds succeed.
- Balances: `ironworks_bank` 1,000, `barbarians_bank` 1,000, `sawmill_mainland_1` 9,999, one building row.

## Notes

- Players are dropped with `empyre`, by decision. Everyone re-registers, and the `EMPYRE` member flag must be set again.
- The `--install` superuser gate was not exercised end to end here, because `opencode` is refused at it.
