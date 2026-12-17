# Iron Works: data-driven items, string menu

Status: implementation complete; connected-session checks remain open in `ironworks-menu.md`.

Decisions (from the user):
- Prices are always read from the database. Keys in `empyre.json` and `zoid6.json` only seed the database.
- Items are dynamic: a new open `shop.__shop_item` row with an Iron Works stock row is a new item.
- Shop item rows have no hotkey; key assignments belong to the menu UI.
- The buy price is a ratio of the sale price (`ironworks.buy_ratio`), rounded down. The ratio seeds the buy price
  only; changing it later does not re-price the shop.
- The database value wins once set.
- `modulepath` decides an item's behaviour. `ironworks_screen` items use the generic path. No module means stock-and-sell only.
- Cannons are a player resource (`resources.cannons`), already loadable onto a ship and installable into a fort.
- The Iron Works menu uses `inputchoice` over `B`, `S`, `L`, `?`, `O` (owner/sysop), and `X`. `O` runs the generic Shop
  Office, whose `R` action is sysop-only. `B` and `S` use `inputshopitemname`: tab completion, exact name first, then a
  unique prefix; an exact name that prefixes another catalog item is confirmed before use, while an ambiguous non-exact
  prefix lists its matches.
- Fort tuning (`fort.cannon_cap`, `fort.cannonballs_per_cannon`) stays in `empyre.json`, not treated as seeds.

## Build order

- [x] 1. Schema: `price` and `buyprice` on `shop.__shop_item` (bbsengine6); no hotkey (dropped, see bbsengine6 migrate_shop_item_drop_hotkey.sql). Backfill and the storage price drop were done earlier.
         Backup and dry run before `zoid6`.
- [x] 2. Completer and resolver in `town/ironworks/main.py`, including exact-prefix confirmation and unique-prefix matching.
- [x] 3. Item-agnostic catalog, quote, buy, sell, and restock operations in `town/ironworks/service.py`.
- [x] 4. String `inputchoice` menu; item actions use the shared Shop transaction path.
- [x] 5. Inventory/owner/ledger views and `--startup` checks for Shop rows and Building consistency.

## Item-agnostic code (complete)

- `empyre.lib.trade` remains the legacy interactive path for non-Shop trades. Iron Works calls the Shop flow instead:
  `bbsengine6.shop.trade` moves Shop stock, and `trade_core.transact_shop_trade` coordinates player stock and BankService
  coin legs in the caller's transaction.
- Per-item purchase/sale functions were removed. Item-specific behavior stays in its owning operation; catalog, quote, and
  stock rules remain item-agnostic.

## Bank currency (step 1 of the currency and ledger plan)

- [x] bank.__account.currency citext not null default 'credits' (bbsengine6 commit 3e84b3b).
- [x] Applied to live zoid6 after a schema backup (backups/zoid6-bank-pre-currency.sql). All 40 accounts are credits.
- [x] bank.account view recreated to show currency.
- [ ] empyre --install sets empyre accounts to coins; casino setup sets casino accounts to tokens (next steps).
- Pre-existing: two test_bank_exchange refusal tests failed before this change and are unrelated to it.
