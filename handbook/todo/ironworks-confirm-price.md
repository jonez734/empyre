# Iron Works: confirm the total before a buy or sell, and no price change in between

Status: done. Race guard: the price is read under the item's stock lock inside the transaction and compared with the confirmed unit; three of the five race tests fail when the guard is removed.

## Decisions (from the user)

- The confirm shows item, count, unit price, and total, then asks yes or no. Only yes reaches the transaction.
- The info screen's inventory shows the sale price and the buy-back price for each item.
- No race: a sysop must not change an item's price between the prompt the player saw and the transaction. The price is
  checked inside the transaction, under the stock lock. If it differs from the confirmed price, the sale is refused and
  nothing is written. The player must confirm again.

## Invariant

The total the player confirmed equals the total the transaction charges. Enforced by passing the confirmed unit price
into the transaction and comparing it, under the same row lock, to the price in `__shop_item`.

## Steps (each a separate commit, test first)

- [x] 1 Inventory shows sale and buy-back prices (`ironworks_info.py`).
- [x] 2 Confirm helper `confirm_sale(item, count, unit, total, direction)` returns True only for yes.
- [x] 3 Buy and sell ask for the count, confirm, then transact only on yes. A no changes nothing.
- [x] 4 Price-change guard inside the transaction. Changed price refuses with "the price changed to X; confirm again".
- [x] 5 Race test: a price change between confirm and charge leaves stock, coins, and items unchanged.

## Not confirmed

- Restock (`R`) moves no money and is not confirmed.
