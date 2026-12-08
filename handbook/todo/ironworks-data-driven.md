# Iron Works: data-driven items, string menu

Status: in progress (build started).

Decisions (from the user):
- Prices are always read from the database. Keys in `empyre.json` and `zoid6.json` only seed the database.
- Items are dynamic: a new `empyre.__shop_item` row is a new item.
- Hotkeys are one hex digit (0-9, A-F), assigned in name order on insert and stored.
- The buy price is a ratio of the sale price (`ironworks.buy_ratio`), rounded down. The ratio seeds the buy price
  only; changing it later does not re-price the shop.
- The database value wins once set.
- `modulepath` decides an item's behaviour. `ironworks_screen` items use the generic path. No module means stock-and-sell only.
- Cannons are a player resource (`resources.cannons`), already loadable onto a ship and installable into a fort.
- The menu is a string menu: `inputchoice` over `B`, `S`, `X`, `R` (sysop), `V` (owner or sysop). `B` and `S` then
  ask for an item with `inputshopitemname`: tab completion, exact-hotkey or exact-name first, then a unique prefix.
- Fort tuning (`fort.cannon_cap`, `fort.cannonballs_per_cannon`) stays in `empyre.json`, not treated as seeds.

## Build order

- [ ] 1. Schema: `price`, `buyprice`, `hotkey` on `empyre.__shop_item`; backfill; drop `empyre.__shop_storage.price`.
         Backup and dry run before `zoid6`.
- [ ] 2. Completer and resolver (`town/ironworks_prompt.py`), tested like casino's `test_action_completion.py`.
- [ ] 3. Generic `buy_item`, `sell_item`, `restock_item`, reading the item's row.
- [ ] 4. The `inputchoice` loop replaces key mode.
- [ ] 5. Info screen and `--startup` checks for every item.

## Notes

- `town/ironworks_screen.py` has an uncommitted edit to the help text that is not part of this plan. Leave it alone.
