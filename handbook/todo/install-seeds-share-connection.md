# Install seeds must share the install's connection

> Superseded: `bank_install._shared` was removed (bc79787). Seeds take the caller's session through `database.connect(args, pool=..., conn=...)`. The install runs as steps in `install.STEPS`.

Status: done in code. Live install still to be run by jam (see reinstall-empyre-for-jam.md).

## Cause

`empyre --install` created the building table on its connection, then `create_sawmill` opened a second connection to read it.
The second connection could not see the table, so the install failed with `relation "empyre.__building" does not exist`.
`create_market` and `create_shop_float` opened their own connections in the same way.

## Fix

- `bank_install._shared(args, pool, conn)` returns the caller's connection when one is given, and otherwise opens and commits
  its own. The install's seeds run on the install's connection.
- `create_sawmill`, `create_market` and `create_shop_float` take `conn=` and use `_shared`.
- `__main__.run_install` passes its connection to the three seeds.

## Checks

- [x] Tests: each seed takes a `conn` parameter, and `create_sawmill` does not open its own connection
      (`test_install_seeds_share_connection.py`).
- [x] Full empyre suite: only the nine known pty failures.
- [x] Rehearsal (`zoid6test`): the building table was dropped and recreated, then the market, sawmill and market float ran on one
      shared connection. The sawmill row was created (count 1, account 9,999) and the market float was seeded.
- [x] The Ironworks float was refused on the rehearsal copy only because that copy has no `ironworks` shop. Live has it.
- [ ] Full `empyre --install` run as jam on live (needs a superuser; `opencode` is refused at the gate, as designed).
