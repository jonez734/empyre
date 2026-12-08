# Fort table and view on zoid6: install

Status: not applied. Needs a superuser to run `empyre --install`. This session runs as `opencode`, which is refused by
design.

## Findings

- [x] `zoid6` has no `empyre.__fort` table and no `empyre.fort` view. `--startup` reports both missing.
- [x] Objects created by hand as `opencode` (`__history`, `__mercs`, `history`, `history_turn`, `mercs`, `player`,
      `__history_id_seq`) are owned by `opencode`, not `zoid6`. `--startup` reports them. `--install` moves them.
- [x] `fort.sql` and the `empyre.fort` view are in the install class list (`startup/main.py` `CLASSES`). Existing
      classes are skipped, so `--install` does not rewrite the `empyre.player` view.
- [x] A dry run on a scratch copy of the schema stopped at the superuser gate, as designed. The scratch database was
      dropped.
- [x] `--install` as `jam` failed at `empyre.__fort`: its foreign key needs `empyre.__island(moniker)`, but `zoid6`'s
      island key was still `name`. Fixed by `sql/migrate_island_moniker.sql` (renames the key, adds `location` and
      `acres`, rebuilds `empyre.island`). Applied to `zoid6test` and `zoid6`; re-run is clean; colony foreign key follows.
- [x] `fort.sql` applies on a copy of the `zoid6` schema (verified).

## Run on zoid6, as `jam` or `postgres`

    scripts/empyre-run.sh --install --databasename zoid6 --bed-disable
    scripts/empyre-run.sh --startup --databasename zoid6 --bed-disable

- [x] Run `--install` again: all 18 classes now ok (fort table and view created). The run then stopped at bank funding.
- [ ] Bank funding needs zoid6's install first. `zoid6_bank` was 0 on `zoid6`, and `empyre --install` refuses to fund
      `empyre_bank` from an empty pool. Run in this order, as superuser:
        1. `zoid6 --install` (issues the 10,000,000 pool to `zoid6_bank`; bed's install is present).
        2. `scripts/empyre-run.sh --install --databasename zoid6 --bed-disable` (funds `empyre_bank` with 100,000).
      Both are idempotent: a rerun funds nothing more. It creates `__fort` and `fort`, moves every empyre relation to `zoid6`, grants roles, creates
      the `empyre:message` identity, and funds `empyre_bank`.
- [ ] Run `--startup`. It must report nothing missing (objects owned by `opencode` are moved by the install's owner pass).

## Environment

- [x] No `/tmp` dependency. `scripts/empyre-run.sh` runs from the checkout's `.venv` with the sibling sources on
      `PYTHONPATH`. `make venv` cannot finish in this sandbox (a `tar` step cannot read `captures/`), so the venv is
      populated directly.
- [x] `.venv/` is git-ignored.

## Ownership fix (applied)

- [x] Transferred the eight `opencode`-owned empyre objects to `zoid6` in one transaction (`__history`, its sequence,
      `__mercs`, `history`, `history_turn`, `island`, `mercs`, `player`). Non-superuser `opencode` is a member of the
      `zoid6` role, which allows `ALTER ... OWNER TO zoid6`. Grants were unchanged and the views return rows.
- [x] `--startup` now reports only `empyre.__fort` and `empyre.fort` missing; the installer creates them.

## Status check after ownership transfer

- [x] Re-read on zoid6: no empyre object owned by `opencode`. The earlier ownership listing was captured before the
      transfer.
- [ ] Remaining: `empyre.__fort` and `empyre.fort` (created by `--install` as superuser).

## State after the install attempt

- [x] `empyre.__fort` and `empyre.fort` exist on zoid6, owned by zoid6 (the installer's class step succeeded).
- [x] No empyre object is owned by a role other than zoid6.
- [ ] `zoid6_bank` does not exist on zoid6 (`bank.__account` has no `*_bank` rows). `zoid6 --install` must run as
      superuser to create it and issue the pool; `opencode` is refused (not a superuser).
- [ ] After `zoid6 --install`, run `scripts/empyre-run.sh --install --databasename zoid6 --bed-disable`, then `--startup`.

## Done

- [x] `zoid6 --install` (as jam): `zoid6_bank` created and issued 10,000,000.
- [x] `empyre --install` (as jam): `empyre_bank` created and funded with 100,000. `zoid6_bank` now 9,900,000.
- [x] `empyre --startup` on zoid6: `startup check ok`.
- [x] Fort table and view live on zoid6, owned by zoid6.
