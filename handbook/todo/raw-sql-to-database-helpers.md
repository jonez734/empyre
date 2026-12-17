# raw SQL to database.insert / update / upsert: scan of empyre and bbsengine6

Goal: row writes in `src/empyre` and bbsengine6 `src/bbsengine6` go through `bbsengine6.database.insert()`,
`update()`, or `upsert()` where those can express the statement. DDL and role bootstrap stay as they are: they are not
row writes, and the helpers cannot run them.

## What the helpers can and cannot express (checked in bbsengine6/py/src/bbsengine6/database.py)

- `insert(args, table, items, **kwargs)`: one row, `insert ... values (...) returning`. No `on conflict`, no
  multi-row `values`. Takes `conn`, `pool`, `commit`, `returnid`, `primarykey`.
- `update(args, table, pk, items, **kwargs)`: `update ... set ... where <primarykey> = %s`. One key only. Returns
  `True` (not the row count). On the pool path it returns `False` on a database error without raising, so a caller
  cannot tell a refused write from a failed one. Ignores `conn` ordering rules beyond taking it.
- `upsert(args, table, items, conflict_columns, update_columns, **kwargs)`: `on conflict ... do update` only. The
  idempotent seeds use `on conflict ... do nothing`, which it does not express.

## Classification

### A. Convertible now (single-row, no conflict clause, single key)

- [x] `empyre/src/empyre/town/ironworks/cannonball_db.py:91` resource writes moved to
      `trade_core.PlayerResourceStock` and the shared Shop transaction path in `town/ironworks/service.py`.
- [ ] `empyre/src/empyre/island/lib.py:70` `update empyre.__island set resources` (single key)
- [ ] `empyre/src/empyre/census_store.py:65` `update empyre.__island set resources` (single key)
- [ ] `empyre/src/empyre/fort/lib.py:176,281,285,353,355` `update ... set resources` / `manifest` (single key)
- [ ] `empyre/src/empyre/combat/island_commit.py:105,111` `update empyre.__player` / `empyre.__island` resources (single key)

Note: these are inside larger transactions that the caller commits. `update()` on a passed `conn` with `commit=False`
keeps that. Check each caller's transaction before converting; the combat commit is one transaction over several rows.

### B. Needs an extension to the helper first (not convertible as is)

- [ ] `on conflict ... do nothing` seeds: `startup/main.py:185,193`, `bank_install.py:172`, `market/seed.py:42,49,54`,
      `town/ironworks/seed.py:65,70`. Needs `insert(..., on_conflict="nothing")`, or a `conflict=` option that maps to
      `do nothing`. bbsengine6 change, with tests.
- [ ] guarded updates: `bank_install.py:105` (`... where moniker = %s and currency <> 'coins'`), and
      `bbsengine6 bank/account.py` `set_currency` (`... and currency <> %s`). Needs a `where` option on `update()`.
- [ ] multi-row ledger writes: `bbsengine6 bank/bank.py` and `bank/transfer.py` (`insert ... values (...), (...)`).
      Keep raw, or add a `insert_many()` helper. Do not change the ledger logic.
- [ ] `for update` locks before a write: `bank/bank.py`, `shop/stock.py`, `shop/restock.py`, `fort/lib.py`. The lock is
      a `select`, not a write, so it stays raw; the write after it can use `update()` on the same `conn`.

### C. Not row writes (leave as they are)

- DDL and role bootstrap: `bbsengine6/backend/checkengine.py` (`CREATE SCHEMA`, `ALTER SCHEMA`),
  `backend/checkwebserverrole.py` (`GRANT`), `database.py` `createschema`.
- Schema objects shipped as `.sql` files under `sql/` and applied by `checkclasses` / `migrate_*`.

## Safety rules for any conversion

- A write that must stop the install on failure must not use `update()` on the pool path, because it returns `False`
  without raising. Convert those on a passed `conn` and check the result, or raise.
- Keep the same transaction: convert with the caller's `conn`, and leave `commit` to the caller.
- Each conversion gets a test that pins the SQL it produces (the helper's SQL, with the same row count and values).

## Order

1. Extend bbsengine6 helpers (B: `on_conflict="nothing"`, `where` on update), with tests.
2. Convert A in empyre, one file per commit.
3. Convert B once the helper supports it.
4. Re-run the empyre and bbsengine6 suites against the saved baselines after each commit.

## Status

- [ ] scan complete (this file)
- [ ] A converted
- [ ] B helper extension
- [ ] B converted
