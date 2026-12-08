# transact() core for trade() and the Iron Works shop

Status: building.

## Decisions (from the user)

1. One transaction. The core takes a connection; the caller owns commit and rollback.
2. The bank account for each engine is a config key. `trade` uses `barbarians_bank`. `ironworks` uses `ironworks_bank`.
3. The trading fee is a config key. The Iron Works has no fee (zero). The fee applies to buys and to buy-backs.
4. `[E]dit` stays in the presentation loop. The core cannot set a resource to an arbitrary value.
5. `trade_fee` in `empyre.json` is kept as a fallback for one release, then removed.
6. Characterisation covers every `trade()` caller: market, dock (navigators and shipyards), ship and shipyard, realtor, investments, harvest.

## Steps (each a separate commit)

- [ ] 01 Characterisation tests for `trade()` (`trade-01-characterise.md`). No behaviour change.
- [ ] 02 Core tests (`trade-02-core-tests.md`). Written first, failing.
- [ ] 03 Core implementation `empyre/trade_core.py` (`trade-03-core.md`).
- [ ] 04 `trade()` delegates to the core (`trade-04-delegate.md`).
- [ ] 05 Iron Works switches to the core (`trade-05-ironworks.md`).
- [ ] 06 Config keys and install seed (`trade-06-config.md`).

## Rules for every step

- Test first. A step is not done until its tests pass on `zoid6test` and the full suite passes.
- No live schema migration in any step. Config keys default to current behaviour.
- Commit each step on its own, with explicit paths.
- `backups/` stays untracked.
