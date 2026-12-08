# 03 transact() core implementation

Status: done (`src/empyre/trade_core.py`). Depends on: 02. Blocks: 04, 05.

File: `src/empyre/trade_core.py`.

## Behaviour

1. Call `stock.lock(conn)`, then `stock.get(conn)`.
2. Buy: refuse if the player's coins do not cover `count * price` plus fee. Sell: refuse if the stock is below `count`.
3. Change the stock through `stock.set(conn, new)`.
4. Move money through the bank service, against `counterparty`: `remove_funds` for a buy, `add_funds` for a sale. The fee is `total * fee_percent / 100`, rounded down, and comes off the amount the player receives or pays.
5. If the bank call returns failure or raises, return `{success: False}` (or re-raise). The caller's transaction rolls back, so the stock change is undone with it.
6. Return `{success, message, stock, coins}`.

## Rules

- No printing. No commit. No `player.save()`.
- The bank service is passed in, so tests can swap in a fake.
- The core never reads config.
- The core never sets a resource to an arbitrary value (no admin edit).

## Tests to pass

All cases in `trade-02-core-tests.md`.
