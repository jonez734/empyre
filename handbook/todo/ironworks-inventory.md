# Iron Works: inventory, restock, and player trade

Status: built on the shop model. Stock lives in `empyre.__shop_storage` (one row per shop and item). Player trade is saved for later (`ironworks-player-trade.md`). Decisions from the user:

- Starting stock comes from config keys.
- A sysop can restock. No supplier for now.
- If stock is depleted, no sale is made.
- Later: players can buy and sell Iron Works items to each other.

## Inventory

- [x] Stock in `empyre.__shop_storage` (shopmoniker, itemmoniker, count), with items in `empyre.__shop_item` (`cannons`, `cannonballs`). Originally built as `empyre.__ironworks` (`30f37e9`); moved to the shop model afterwards (`ae65b09`).
- [x] A sale takes its count from stock. A sale larger than stock is refused, with no coins taken and no stock changed. (`30f37e9`)
- [x] Starting stock from config: `ironworks.start_cannons`, `ironworks.start_cannonballs` in zoid6.json (default 0). (`70258a2`)
- [x] The stock row is created at install with the configured starting count. A rerun changes nothing. (`70258a2`)

## Restock (sysop only)

- [x] A sysop adds stock to an item. Refused for anyone else. Refused for a count below 1. (`04c7e96`)
- [x] Restock writes the stock row only; it takes no coins.

## Player trade (later)

- [ ] Players buy and sell Iron Works items to each other. Saved for later: see `ironworks-player-trade.md`.
- [ ] Decide the price rule (fixed or player-set) before building. See `ironworks-player-trade.md`.

## Notes

- Coins from a sale still go to `ironworks_bank` (built).
- A depleted item shows "sold out" in the Iron Works; no coins are taken.
