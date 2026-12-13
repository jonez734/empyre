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
  ask for an item with `inputshopitemname`: tab completion, exact name first, then a unique prefix. Items carry no hotkey.
- Fort tuning (`fort.cannon_cap`, `fort.cannonballs_per_cannon`) stays in `empyre.json`, not treated as seeds.

## Build order

- [x] 1. Schema: `price` and `buyprice` on `shop.__shop_item` (bbsengine6); no hotkey (dropped, see bbsengine6 migrate_shop_item_drop_hotkey.sql). Backfill and the storage price drop were done earlier.
         Backup and dry run before `zoid6`.
- [ ] 2. Completer and resolver (`town/ironworks_prompt.py`), tested like casino's `test_action_completion.py`.
- [ ] 3. Generic `buy_item`, `sell_item`, `restock_item`, reading the item's row.
- [ ] 4. The `inputchoice` loop replaces key mode.
- [ ] 5. Info screen and `--startup` checks for every item.

## Notes

- `town/ironworks_screen.py` has an uncommitted edit to the help text that is not part of this plan. Leave it alone.

## Item-agnostic code (in progress)

- `empyre.lib.trade` is the barbarian trading post's interactive loop. It mutates the player in memory and debits
  the bank, but it does not write shop stock or credit a shop account, and it is not transactional. The shop does
  not reuse it as its engine. The shop borrows its pattern: the price as a value, `player.getresource` for the
  resource, and a debit with a refund if it fails.
- [ ] Remove the per-item purchase and sale functions (`buy_balls`, `buy_cannons`, `sell_to_ironworks`) and the old
      key-mode callers (`ironworks.py` buy path, `ironworks_menu.py`). The string menu and `buy_item` /
      `sell_item` / `restock_item` replace them.
- [ ] Item-specific rules (fort install, the fire rule) stay only where they apply, keyed by `modulepath`, not
      scattered through the sale code.

## Bank currency (step 1 of the currency and ledger plan)

- [x] bank.__account.currency citext not null default 'credits' (bbsengine6 commit 3e84b3b).
- [x] Applied to live zoid6 after a schema backup (backups/zoid6-bank-pre-currency.sql). All 40 accounts are credits.
- [x] bank.account view recreated to show currency.
- [ ] empyre --install sets empyre accounts to coins; casino setup sets casino accounts to tokens (next steps).
- Pre-existing: two test_bank_exchange refusal tests failed before this change and are unrelated to it.
