# 04 trade() delegates to the core

Status: done. Depends on: 01, 03. Blocks: nothing. The core has an explicit `coins` input so trade() checks the player's own coins, as it always has. trade() moves only the player's side (no counterparty leg), as characterised; the counterparty leg is for the shops (05).

## Changes

- [x] `trade()` keeps its prompts, `[Y]our stats`, the bottom bar, and `[E]dit`.
- [x] Each `B` or `S` calls `transact` with a player-resource adapter (`lock` is a no-op, `get` and `set` use
      `getattr`/`setattr` on the player), the price, the fee, and the counterparty.
- [x] After success, `trade()` still sets `player.coins` from the bank and calls `player.save()`.
- [x] The fee comes from `trade.fee_percent` in config. If that key is absent, it falls back to `trade_fee` in
      `empyre.json` (kept for one release).
- [x] The counterparty comes from `trade.counterparty` in config; default `barbarians_bank`.

## Done when

- [x] All 01 characterisation tests pass unchanged.
- [x] The full suite passes.
- [x] Every caller in 01 still works.
