# 05 Iron Works switches to the core

Status: open. Depends on: 03. Blocks: nothing.

## Changes

- [ ] `buy_item` and `sell_item` call `transact` with a `__shop_storage` adapter (lock with `for update`, get and set
      the row's count), the item's row price (buy) or buyprice (sell), `fee_percent` from `ironworks`, and
      `counterparty` `ironworks_bank`.
- [ ] The player's resource write and the stock change run on the same connection, committed once.
- [ ] A failed bank call leaves the stock unchanged in the database (test against `zoid6test`).
- [ ] Refund-on-failed-credit code is removed; the single transaction replaces it.

## Done when

- [ ] `test_ironworks_generic_db.py` passes.
- [ ] A new test shows a failed bank call leaves `__shop_storage` unchanged.
- [ ] The full suite passes.
