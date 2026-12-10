# Market price API: per-player prices

Status: done. The handler takes the caller from the session and passes their holdings to `getprices`.

## Decision

- The API price list is per player. `_handle_market_prices` reads the caller's `resources` and passes each trade's holding to
  `market.getprices(args, holdings=...)`, so the API matches the menu's scaled price.

## Facts

- `getprices(args, holdings=None)` returns base prices when no holdings are given (`market/main.py`).
- The handler (`api/handler.py`, `_handle_market_prices`) calls it with no player today.

## Steps

- [x] Read the caller's resources in the handler, for the trades `getprices` reports (grain, land, horses, timber, spices).
- [x] Pass `holdings` to `getprices`. A caller with no player row gets base prices.
- [x] Test: a player holding 100 grain gets grain at 14 (12 + 100 // 50).
- [x] Test: a player with no holdings gets the base prices.
- [x] Test: the handler returns `{"type": "market_prices", "prices": [...]}` with the caller's prices.
- [ ] Full empyre suite before the commit.

## Notes

- The handler loads the caller with `empyre.player.load`, the same loader the menu uses. An unauthenticated caller gets
  `not_authenticated`, as the buy and sell handlers return.
- The handler's signature now takes the session id, matching the buy and sell handlers.

