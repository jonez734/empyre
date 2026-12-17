# Move shop items and stock to bbsengine6 (option B)

Status: complete. The item and stock tables moved to the bbsengine6 `shop` schema and key to the shared
record `shop.__shop`. The Empyre town row `empyre.__shop` stays in Empyre as menu wiring. The original migration plan
temporarily assigned global hotkeys; a later schema migration dropped them because keys belong to menu UI, not item data.
The item owner column was dropped (unused, 0 rows on live).

Historical live state before migration: `empyre.__shop_item` had 2 rows (`cannonballs`, `cannons`);
`empyre.__shop_storage` had 2 rows (`ironworks`: 19 cannonballs, 3 cannons). Current item/stock rows are in
`shop.__shop_item` and `shop.__shop_storage`.

## bbsengine6 (tests first)

- [x] `sql/shop_item.sql`: `shop.__shop_item` (moniker, status, price, buyprice, modulepath, dateupdated; no hotkey).
- [x] `sql/shop_item_view.sql`: `shop.shop_item` view with `dateupdatedlocal`.
- [x] `sql/shop_storage.sql`: `shop.__shop_storage`, primary key (shopmoniker, itemmoniker), FKs to `shop.__shop` and
  `shop.__shop_item`, `on update cascade on delete cascade`, `count >= 0`.
- [x] `sql/shop_storage_view.sql`: `shop.shop_storage` view with `dateupdatedlocal`.
- [x] Add the four objects to `checkbank.BANK_CLASSES` in dependency order, and to the drop-for-recreate file.
- [x] Move `stock.py` to `bbsengine6/shop/stock.py`, with its tests (names no shop).
- [x] Move `restock.py` to `bbsengine6/shop/restock.py`, with its tests.
- [x] Move `office.py` to `bbsengine6/shop/office.py`. Rewrite its tests against bbsengine6 `io` and `member`.
- [x] Export the three modules from `bbsengine6/shop/__init__.py`.

## Migration (rehearse on zoid6test, then live)

- [x] Back up `empyre` and `shop` schemas on `zoid6test`.
- [x] Create the `shop` tables and views on `zoid6test`.
- [x] Copy the 2 items and 2 stock rows, keying stock to `shop.__shop`.
- [x] Drop `empyre.shop_storage`, `empyre.shop_item` views, then `empyre.__shop_storage`, `empyre.__shop_item`, and the item owner column.
- [x] Verify counts, and that a second run changes nothing.
- [x] Back up `empyre` and `shop` on live `zoid6`.
- [x] Create the new `shop` objects on live (`opencode` can do this).
- [x] Copy the data on live.
- [x] Drop the old `empyre` views and tables on live (needs `jam`).
- [x] Verify on live with a sysop run.

## empyre

- [x] `startup/main.py` CLASSES: remove the old item and stock entries; the install's table checks name the new ones.
- [x] `install.py`: the install table list names the new tables.
- [x] `town/ironworks/seed.py`: seed the shared catalog and stock rows.
- [x] `town/ironworks/main.py` and `town/ironworks/service.py`: read/write the shared tables, prompt for catalog items, and
      run transactions through the shared Shop API.
- [x] `town/ironworks.py` docstring: names the new table.
- [x] Update the about 13 test fixtures that write the old tables, including `conftest.py`.
- [x] Remove empyre's `shop/stock.py`, `shop/restock.py`, `shop/office.py` once callers point at bbsengine6.
- [x] Remove the old SQL files for `__shop_item`, `__shop_storage`, `shop_item`, `shop_storage` once nothing loads them.

## Docs and commits

- [x] Update `bbsengine6/handbook/specs/shop.md`: remove the "not here" section, document the items and stock.
- [x] CHANGELOG entry in bbsengine6.
- [x] Run the full bbsengine6 suite and the full empyre suite.
- [x] bbsengine6 commit first (SQL, package, tests, docs).
- [x] empyre commit second (callers, removed copies, todo file). Not before the live migration has run.
- [x] Nothing pushed. The user pushes from their terminal (reminder, not a task).
