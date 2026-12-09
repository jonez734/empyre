# Apply the drop-file view recreate on live zoid6

Status: open, needs a sysop (`jam`). The drop file is in bbsengine6 (`py/src/bbsengine6/sql/drop_views_for_recreate.sql`)
and was committed in `faa34c2`. Its new entries are not yet applied to live `zoid6`.

Why: `bank.account`, `bank.transaction` and `shop.shop` are plain `create view`. A column change (such as `shopmoniker`)
makes `create or replace` fail, so the views must be dropped, then recreated by startup.

- [x] Rehearsed on `zoid6test`: drop, then recreate the views from their source files (not from the dump).
- [x] Rehearsed on `zoid6test`: `--startup` against `zoid6test` could not reach the recreate step (its checks failed on
  object ownership and an empty `shop.__shop`). The rehearsal did not prove startup order.
- [ ] Back up the affected schemas on live `zoid6`:
  `pg_dump -d zoid6 -n bank -n shop -n engine -f backups/zoid6-views-pre-drop.sql`
- [ ] Quiet window: `engine.session` is in use by running sessions.
- [ ] Drop the views as a sysop: `psql -d zoid6 -v ON_ERROR_STOP=1 -f py/src/bbsengine6/sql/drop_views_for_recreate.sql`
- [ ] Run startup so `checkclasses` and `checkbank` recreate them (see `live-zoid6-install-startup.md`).
- [ ] Verify: `bank.transaction` has `shopmoniker`; `select count(*) from shop.shop` runs.
- [ ] Verify the views are owned by `zoid6`, not `jam` or `opencode`, and that the grants are in place.

Notes:
- `engine.folder` and `engine.session` are in the same drop file. Startup recreates them from `checkclasses`.
- `checkbank` only creates a view when it is missing (`classexists`), so the drop is what makes a changed view take effect.
