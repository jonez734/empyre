# 05 Iron Works switches to the core

Status: done. Depends on: 03. Blocks: nothing.

## Resolution

The core now takes the change in the **player's** holding as an explicit signed `delta`, and each stock adapter
applies it (`check(conn, delta)`, `apply(conn, delta)`). The core never infers a gain or a loss from buy and sell.
The shop's row moves opposite to the player's items, and `_ShopStock` negates the delta; `_Both` moves the shop's row
and the player's items together, so a refusal on either side refuses both, and a rollback undoes both.

- [x] `buy_item` and `sell_item` run in one transaction on one connection through `transact`.
- [x] A failed bank call leaves `__shop_storage` and the player's items unchanged (test against `zoid6test`).
- [x] The old two-commit helpers (`_sell_stock`, `_take_and_credit`) are removed.
- [x] Tests: `test_ironworks_one_transaction.py` (4), `test_ironworks_generic_db.py` (10).
