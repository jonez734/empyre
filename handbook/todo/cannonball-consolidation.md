# Consolidate cannonball code into fort/ and the Iron Works shop; remove items/

Status: superseded/completed by `handbook/todo/shop-bank-consistency.md` and
`handbook/specs/shops-and-buildings.md`. The Iron Works DB/domain behavior now
lives in `town/ironworks/service.py`; its terminal prompts and presentation live
in `town/ironworks/main.py`; the legacy `cannonball_db.py`, `info.py`, `lib.py`,
`prompt.py`, and `string_menu.py` modules have been removed. The fort install
remains in `empyre.fort.lib`.

The decisions and steps below are retained as historical context; their old
module paths and unchecked boxes are not current implementation instructions.

## Decisions (do not revisit)

- The fort's cannonball rules live in `src/empyre/fort/cannonball.py`: `balls`, `fire`, `defence_cannonballs`, and the pure
  install rule `install_amount`.
- The locked install (database I/O) lives in `src/empyre/fort/lib.py`, next to `transfer_install`, with the same ownership
  and lock pattern.
- The cannonball cap stays hard-coded at 10 per cannon in `fort/cannonball.py` until `fort.cannonball_cap_per_cannon` moves to
  `empyre.json`.
- `restock` and `restock_item` are removed from `town/ironworks/cannonball_db.py`. The Iron Works screen calls
  `bbsengine6.shop.restock.add` and translates its result dict.
- `town/ironworks/cannonball_db.py` keeps the Iron Works shop code: `set_owner`, `clear_owner`, `_ShopStock`, `_PlayerItems`,
  `_Both`, `_shop_trade`, `buy_item`, `sell_item`.
- `src/empyre/items/` is removed once nothing imports it.

## Problems found

- `town/ironworks/cannonball_db.py` imports `from .items import cannonball`, which resolves to a missing package. Eighteen
  tests fail on it.
- `install_balls` calls `cannonballs.install`, which does not exist. The install is broken today.
- `restock` and `restock_item` duplicate `bbsengine6.shop.restock.add`.

## Steps

### 1. Fort cannonball rules

- [x] Create `src/empyre/fort/cannonball.py` with `balls`, `fire`, `defence_cannonballs` (moved from `items/cannonball.py`,
  unchanged in behaviour).
- [ ] Add `install_amount(have, held, amount, cap)` to `fort/cannonball.py`: refuse a non-positive amount, refuse when the
  player holds fewer than `amount`, and refuse when the fort would go past `cap`. Returns `(left, after)`.
- [ ] Add `CANNONBALLS_PER_CANNON = 10`, and `cannonball_cap(cannons) -> cannons * CANNONBALLS_PER_CANNON`.
- [x] Tests (`test_fort_cannonball.py`): `balls` reads the stock; `fire` takes from the fullest fort first and returns the
  original order; `defence_cannonballs` sums the stock; `install_amount` refuses 0, refuses more than the player holds,
  refuses past the cap, and accepts an install that lands exactly on the cap.
- [x] Test: the cap is 10 per cannon (4 cannons gives 40).

### 2. Locked install in fort/lib.py

- [x] Add `install_balls(args, playermoniker, islandmoniker, fortmoniker, amount, pool=None) -> dict` to `fort/lib.py`. One
  transaction: lock the fort row, refuse when the fort is not on the island, lock the player row, read both stocks, call
  `install_amount` with `cannonball_cap` (from the fort's cannons), write both rows.
- [x] Tests (`test_fort_install_balls_io.py`, zoid6test, rows removed afterwards): a valid install moves the balls; a refusal
  (not on the island, short, past the cap) changes neither row; the install commits both sides together.

### 3. Iron Works: imports and restock

- [ ] `town/ironworks/cannonball_db.py`: remove `restock` and `restock_item`. Remove the old `install_balls` (its I/O is now in
  `fort/lib.py`). Import the rules from `empyre.fort` (not `.items`).
- [ ] `town/ironworks/string_menu.py` (`cannonball_db.restock_item` at line 85): call `bbsengine6.shop.restock.add` for the
  `cannonballs` item on the `ironworks` shop, and translate its result for the screen.
- [ ] Tests: the restock menu path still reports the new stock, and a non-sysop is refused.

### 4. Remove items/

- [ ] Delete `src/empyre/items/cannonball.py` and the `items/` package once nothing imports it (`rg` shows zero importers).
- [ ] Test: `empyre.items` does not import (guards against re-adding it).

### 5. Repoint tests

- [ ] Repoint the test files that import `empyre.items.cannonball` or `install_balls` to `empyre.fort.cannonball` and
  `empyre.fort.lib`: `test_fort_install_balls.py`, `test_ironworks_owner.py`, `test_ironworks_string_menu.py`,
  `test_ironworks_price_race.py`, `test_ironworks_buy_sell_confirm.py`, `test_ironworks_one_transaction.py`,
  `test_ironworks_generic_db.py`, `test_ironworks_owner_shared_record.py`, `test_ironworks_shop_moniker_single_source.py`.
- [ ] Run each repointed file. Any test that asserts the old restock behaviour moves to the shared restock.

### 6. Commits

- [ ] Commit A: `fort/cannonball.py` and its tests (step 1). Full empyre suite first.
- [ ] Commit B: `fort/lib.py` install I/O and its tests (step 2).
- [ ] Commit C: Iron Works import fix and restock removal (step 3), plus the test repoints (step 5).
- [ ] Commit D: remove `items/` (step 4).
- [ ] Then the market package, the Iron Works rename, and the leftovers, in that order.
- [ ] Full empyre suite before each commit. The nine pty failures are the only expected ones.
- [ ] Nothing pushed.
