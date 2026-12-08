# empyre.player view and column name drift

Status: resolved. Canonical name: `daterankchanged` (the repo's `sql/player.sql`).

Found while applying the attacks-per-day migration. `zoid6` had `datepromoted`; `zoid6test` had
`daterankchanged` with an out-of-date view.

- [x] Decide the canonical name: `daterankchanged`.
- [x] Rename migration `sql/migrate_rank_changed_column.sql`: renames `datepromoted` to `daterankchanged` only if the
      old name exists and the new one does not, then rebuilds `empyre.player`. Safe to re-run.
- [x] Applied to `zoid6test`, then re-run there: ok.
- [x] Applied to `zoid6`, then re-run there: ok. The view has the table's columns, the two attack fields, and both
      local-time columns. Grants unchanged.
- [x] Full suite after the rename: 1428 passed, 37 skipped, 2 xfailed.
- [ ] The bbsengine6 capture `captures/player_new.py` still says `datepromoted`. It is a historical snapshot; leave it.

Earlier incident: a view recreate on `zoid6` failed after the view had been dropped; it was restored by hand before
this migration was written. The migration now checks before it renames.
