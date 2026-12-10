# Market price API: `market.getprices` is missing (deferred)

Status: open, deferred by the user. The market price API path is broken until this is done.

Facts:
- `src/empyre/api/handler.py` (`_handle_market_prices`, about line 547) calls `market.getprices(self.args)` and returns the result
  as `market_prices`.
- Nothing defines `getprices`. The API path fails today.
- No test covers the market price API (`market_prices`, `getprices`, `_handle_market`).

Todo:
- [ ] Decide what the API returns: each trade's current price from the `RESOURCES` base and the `market.py` divisor (the same
  formula the market menu shows: `base + holding // divisor`), for the player making the call.
- [ ] Add `getprices(args, player=None)` to `src/empyre/market/main.py` (after the package move) or to `market.py` if the move
  has not happened yet.
- [ ] Test: `getprices` returns grain 12 at holding 0, horses 80 at holding 0, and includes land (its base is a literal).
- [ ] Test: the API handler returns `{"type": "market_prices", "prices": ...}`.
- [ ] Decide whether the price list is per player or the shop's fixed prices (`shop.__shop_item`). The menu shows per-player
  prices, so the default is per player.
- [ ] Full empyre suite before the commit. The nine pty failures remain the only expected failures.
