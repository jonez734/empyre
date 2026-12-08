# 02 transact() core tests (written first, failing)

Status: done (11 passing, `src/tests/test_trade_core.py`). Depends on: 01. Blocks: 03.

Run against `zoid6test` with scratch rows, removed afterwards.

## Cases

- [ ] Buy moves coins from the player to the counterparty and adds stock to the player.
- [ ] Sell moves coins from the counterparty to the player and removes stock.
- [ ] The fee is taken from the total, rounded down, on buy and on sell.
- [ ] A zero fee moves the full total.
- [ ] Insufficient coins on buy: refused, nothing written.
- [ ] Insufficient stock on sell: refused, nothing written.
- [ ] Bank refuses the money call after the stock change: the whole transaction rolls back (stock and coins unchanged).
- [ ] Bank raises: the transaction rolls back and the error propagates.
- [ ] The counterparty account is the one passed in (from config), not a hard-coded name.
- [ ] The stock adapter's `lock` is called before `get`, so two concurrent sales cannot both see the same stock.
- [ ] `transact` never commits and never prints (the connection is the caller's).

## Shape

`transact(conn, args, *, moniker, item, count, direction, price, fee_percent, counterparty, stock)` returns
`{success, message, stock, coins}`.

`stock` is an adapter with `lock(conn)`, `get(conn)`, and `set(conn, value)`.
