# History table and views

Status: not started. Depends on: none. Blocks: island-census, census-applied-to-serfs.

A generic per-turn history store, so islands now and players or empire summaries later
can share one table with no schema change per subject type.

## Schema

`src/empyre/sql/history.sql`, `CREATE ... IF NOT EXISTS`, safe to re-run:

    create table if not exists empyre.__history (
        id          bigserial primary key,
        subjecttype text        not null,   -- 'island', 'player', ...
        subjectkey  citext      not null,   -- island or player moniker
        turnts      timestamptz not null,   -- the play's datelastplayed
        metric      text        not null,   -- 'births', 'natural_deaths', 'captured', 'colony', ...
        value       bigint      not null,
        datecreated timestamptz not null default now(),
        unique (subjecttype, subjectkey, turnts, metric)
    );

Long format: a new metric is a new `metric` string, not a column.

## Turn key

`turnts` is `player.datelastplayed`, which `play.py:55` already sets on every play.
No change to `empyre.__player`. `turncount` is not used as the key because it can move
backward (sysop edit, Zircon quest) and it caps at 99 (`play.py:60`).

## Writes

- Upsert with `on conflict (subjecttype, subjectkey, turnts, metric) do update`, so a
  re-run of the same play replaces its values rather than doubling them.
- All rows for one play share one `turnts` value.
- Writes happen inside the per-play transaction (see census-applied-to-serfs).

## Views

- `empyre.history`: display view. Same shape as `empyre.island` and `empyre.fort`:
  adds `datecreatedlocal` via `timezone(currentmember.tz, datecreated)`.
- `empyre.history_turn`: pivot of one row per (subjecttype, subjectkey, turnts), with
  columns `births`, `natural_deaths`, `captured`, `colony` (sum ... filter by metric).
- Grants follow the other empyre views: `select` to `term, web, sysop`; `all` to
  `term, sysop`.

## Live database

1. Back up the schema: `pg_dump -n empyre -f <backup>` (store under `backups/`).
2. Apply `history.sql` to `zoid6test`, run the history tests against it.
3. Apply to `zoid6` only after step 2 passes.

## Tests (write first)

- Upsert: writing the same (subject, turnts, metric) twice leaves one row with the
  latest value.
- Pivot: `history_turn` returns one row per turn with each metric in its own column,
  zero when absent.
- View: `datecreatedlocal` is present and uses the member's `tz`.
