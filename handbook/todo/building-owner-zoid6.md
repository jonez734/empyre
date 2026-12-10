# Move the building table and view to zoid6 (superuser)

Status: done. Run by `jam`; verified on live. `opencode` cannot change the owner of an object it does not own.

Facts:
- `empyre.__building` and `empyre.building` were created by `opencode` on live, so `opencode` owns them. The other `empyre`
  tables are owned by `zoid6`.
- The schema `empyre` is owned by `zoid6`.

Commands for `jam`, to run on `zoid6` (back up `empyre` first):

    pg_dump -d zoid6 -n empyre -f backups/zoid6-empyre-pre-owner-change.sql
    psql -d zoid6 -v ON_ERROR_STOP=1 -c "ALTER TABLE empyre.__building OWNER TO zoid6;" \
                                    -c "ALTER VIEW empyre.building OWNER TO zoid6;"

Then verify:

    psql -d zoid6 -Atc "select c.relname, pg_get_userbyid(c.relowner) from pg_class c join pg_namespace n on n.oid=c.relnamespace where n.nspname='empyre' and c.relname in ('__building','building');"

Expected: both rows show `zoid6`.

- [x] Run the backup and the two ALTER commands as `jam`.
- [x] Verify both objects show `zoid6`.
- [x] Confirm the sawmill still seeds (a rerun leaves `sawmill_mainland_1` unchanged: 1 row, balance 9,949).
