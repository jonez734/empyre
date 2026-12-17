# Iron Works: inventory, restock, and player trade

Status: built on the shared Shop model. Stock lives in `shop.__shop_storage` (one row per shop and item); catalog rows live
in `shop.__shop_item`. Decisions from the user:

- Starting stock comes from config keys.
- A sysop can restock through the generic Shop Office. Restocking charges the Shop's account at the item's buy-back price.
- If stock is depleted, no sale is made.
- Direct player-to-player trading remains a separate, deferred feature (`ironworks-player-trade.md`).

## Inventory

- [x] Stock in `shop.__shop_storage` (shopmoniker, itemmoniker, count), with items in `shop.__shop_item` (`cannons`, `cannonballs`). Originally built as `empyre.__ironworks` (`30f37e9`); moved to the shared Shop model afterwards (`ae65b09`).
- [x] A sale takes its count from stock. A sale larger than stock is refused, with no coins taken and no stock changed. (`30f37e9`)
- [x] Starting stock from config: `ironworks.start_cannons`, `ironworks.start_cannonballs` in zoid6.json (default 0). (`70258a2`)
- [x] The stock row is created at install with the configured starting count. A rerun changes nothing. (`70258a2`)

## Restock (sysop only)

- [x] A sysop adds stock to an item. Refused for anyone else. Refused for a count below 1. (`04c7e96`)
- [x] Restock uses `bbsengine6.shop.restock.add`; it charges the Shop account and updates stock in the same transaction.

## Shop buy/sell

- [x] Players buy Shop stock and sell holdings back to the Iron Works through `bbsengine6.shop.trade`.
- [x] Price confirmation, player holdings, Shop stock, and Bank legs use the shared transactional path.

## Player-to-player trade (later)

- [ ] Players buy and sell Iron Works items directly to each other. See `ironworks-player-trade.md` for the separate market rules.

## Notes

- Coins from a sale still go to `ironworks_bank` (built).
- A depleted item shows "sold out" in the Iron Works; no coins are taken.
