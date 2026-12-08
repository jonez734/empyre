# Empyre SQL: table and view files split

Status: split committed and live. Shop model added (`__shop`, `__shop_item`, `__shop_storage`). Live install and --startup pass on zoid6.

## Convention

- [x] `__<name>.sql`: the table and its table grants.
- [x] `<name>.sql`: the view and its view grants. Every view carries the player's timezone (`engine.__member.tz`).
- [x] Table-only objects (the shop tables: `__shop.sql`, `__shop_item.sql`, `__shop_storage.sql`) have a table file and a view file each; `migrate_shop_storage.sql` is a one-off, not a class.
- [x] Views are re-runnable: `create or replace`, or `drop` then `create` where the column list changes.

## Files split

- [x] island, player, fort, colony, newsentry, mercs, history, ship.
- [x] `history_turn` gained `turntslocal`; `newsentry` gained `datecreatedlocal`.
- [x] `mercs` view: trailing comma removed (would not parse on a fresh database).

## Checked

- [x] Fresh schema: every class file applies in install order.
- [x] Existing schema: every view file re-applies over the existing objects.
- [x] `test_sql_split.py` enforces the convention for every mixed file.

## Live (zoid6)

- [x] Run as superuser: `scripts/empyre-run.sh --install --databasename zoid6 --bed-disable`, then `--startup`. Both pass.
- [x] Confirm the new views exist with the timezone columns (`datecreatedlocal`, `turntslocal`).
