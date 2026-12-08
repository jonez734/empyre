# 04 trade() delegates to the core

Status: open. Depends on: 01, 03. Blocks: nothing.

## Changes

- [ ] `trade()` keeps its prompts, `[Y]our stats`, the bottom bar, and `[E]dit`.
- [ ] Each `B` or `S` calls `transact` with a player-resource adapter (`lock` is a no-op, `get` and `set` use
      `getattr`/`setattr` on the player), the price, the fee, and the counterparty.
- [ ] After success, `trade()` still sets `player.coins` from the bank and calls `player.save()`.
- [ ] The fee comes from `trade.fee_percent` in config. If that key is absent, it falls back to `trade_fee` in
      `empyre.json` (kept for one release).
- [ ] The counterparty comes from `trade.counterparty` in config; default `barbarians_bank`.

## Done when

- [ ] All 01 characterisation tests pass unchanged.
- [ ] The full suite passes.
- [ ] Every caller in 01 still works.
