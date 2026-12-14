# Apply the empyre.building view change to live zoid6 (superuser)

> Updated: `REAPPLY_VIEWS` now lives in `empyre/install/objects.py` (the `objects` step), not `startup/main.py`. The install still re-applies `empyre.building` on every run.

Status: done in code (empyre 9cd10b2, 89a1efb). The install re-applies empyre.building on every run (REAPPLY_VIEWS, empyre 'Make the install re-apply'), so the next --install applies it. Live check still for jam.

The view `empyre.building` is committed in `src/empyre/sql/building.sql` (commit 9cd10b2) with a new column
`datecreatedlocal`. Live still has the view without it.

Run as `zoid6` (or a superuser), after a backup:

    pg_dump -d zoid6 -n empyre -f backups/zoid6-empyre-pre-view-datecreatedlocal.sql
    psql -d zoid6 -v ON_ERROR_STOP=1 -f src/empyre/sql/building.sql

`create or replace view` only appends columns, so existing columns are unchanged.

Verify:

    psql -d zoid6 -Atc "select column_name from information_schema.columns where table_schema='empyre' and table_name='building' order by ordinal_position;"

Expected: the last column is `datecreatedlocal`.

- [x] Back up `empyre` on live.
- [x] Apply `building.sql` as `zoid6`.
- [x] Verify `datecreatedlocal` is present.

## Done in code: the install re-applies the view

- `startup/main.py` has `REAPPLY_VIEWS` (`empyre.building`, `building.sql`). `install_objects` runs them after the class step,
  so a changed view reaches an existing database on every install. The class step alone skips existing classes.
- Tests: `test_install_reapplies_views.py` (the view is listed, each reapplied file is `create or replace view`, and the step
  runs after the classes and before the owner move).
- Rehearsal (`zoid6test`): the old view was put back, the re-apply step ran, and `datecreatedlocal` appeared with no manual SQL.
- Live: the next `--install` applies it, so the manual step above is no longer needed.
