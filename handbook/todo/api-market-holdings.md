# Market price API: per-player prices

Status: open. Decided with the user.

## Decision

- The API price list is per player. `_handle_market_prices` reads the caller's `resources` and passes each trade's holding to
  `market.getprices(args, holdings=...)`, so the API matches the menu's scaled price.

## Facts

- `getprices(args, holdings=None)` returns base prices when no holdings are given (`market/main.py`).
- The handler (`api/handler.py`, `_handle_market_prices`) calls it with no player today.

## Steps

- [ ] Read the caller's resources in the handler, for the trades `getprices` reports (grain, land, horses, timber, spices).
- [ ] Pass `holdings` to `getprices`. A caller with no player row gets base prices.
- [ ] Test: a player holding 100 grain gets grain at 14 (12 + 100 // 50).
- [ ] Test: a player with no holdings gets the base prices.
- [ ] Test: the handler returns `{"type": "market_prices", "prices": [...]}` with the caller's prices.
- [ ] Full empyre suite before the commit.
