# 05 Iron Works switches to the core

Status: BLOCKED. Depends on: 03. Blocks: nothing.

## Why it is blocked

The core's stock contract assumes the holding that changes is the one the player is buying from or selling to, and the
holding gains on a buy. A shop purchase is the reverse: the shop's row must lose stock when a player buys, while the
money flows from the player to the shop. Expressing that with the current `transact` required sign inversions in the
adapter, which made the shop gain stock on purchases. Trial edits to the sign did not converge, so nothing was committed.

The work-in-progress diff is kept out of the tree (`/tmp/trade05-wip.diff`, and the test at
`/tmp/test_ironworks_one_transaction.py.wip`). Those paths are not durable; re-create them from this note if needed.

## Decision needed

Make the core's stock adapter carry the direction of change explicitly (for example, `stock.apply(conn, delta)`), instead
of the core inferring a gain or loss from buy and sell. That changes `transact`'s public shape and needs the
characterisation of trade() re-run. Confirm before building.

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
