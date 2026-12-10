# Apply the empyre.building view change to live zoid6 (superuser)

Status: open. Needs `zoid6` or a superuser. `opencode` cannot replace a view it does not own.

The view `empyre.building` is committed in `src/empyre/sql/building.sql` (commit 9cd10b2) with a new column
`datecreatedlocal`. Live still has the view without it.

Run as `zoid6` (or a superuser), after a backup:

    pg_dump -d zoid6 -n empyre -f backups/zoid6-empyre-pre-view-datecreatedlocal.sql
    psql -d zoid6 -v ON_ERROR_STOP=1 -f src/empyre/sql/building.sql

`create or replace view` only appends columns, so existing columns are unchanged.

Verify:

    psql -d zoid6 -Atc "select column_name from information_schema.columns where table_schema='empyre' and table_name='building' order by ordinal_position;"

Expected: the last column is `datecreatedlocal`.

- [ ] Back up `empyre` on live.
- [ ] Apply `building.sql` as `zoid6`.
- [ ] Verify `datecreatedlocal` is present.
