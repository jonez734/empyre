# Iron Works: Shop menu and Office

Status: built. Key I in the town opens the Iron Works menu.

## Options

- [x] B Buy an item from the open Shop catalog; use completion, exact-name precedence, and unique-prefix resolution.
- [x] S Sell an item to the Shop at its current buy-back quote; confirm exact names that also prefix another item.
- [x] L List Shop stock and sale prices.
- [x] ? / F1 Help.
- [x] O Open the generic Shop Office (owner/sysop); sysop-only restocking lives there.
- [x] X Leave the Iron Works.

## Built on

- `town/ironworks/main.py`: terminal prompts, item resolution/confirmation, presentation, and `inputchoice` loop.
- `town/ironworks/service.py`: UI-neutral catalog, quote, inventory, owner, buy, sell, and restock operations.
- `bbsengine6.shop.trade`: shared Shop price/stock operations; Empyre's transaction core supplies the player and Bank legs.
- Tests: `test_ironworks_prompt.py`, `test_ironworks_buy_sell_confirm.py`, `test_ironworks_service_ui_neutral.py`, and Shop trade tests.

## Checked

- [x] Option, item-resolution, confirmation, and transaction behavior is covered by focused automated tests.
- [x] The loop exits on X; Shop refusals and confirmations keep stock and Bank legs in one transaction.

## Open

- [ ] Live check in a connected session (help text, prompts, and the sysop restock path).
- [ ] Decide whether player sales should trigger a separate restock action (see `ironworks-restock.md`).

## Live state on zoid6 (after `empyre --install`)

- [x] `empyre --install` passes; `--startup` reports ok.
- [x] `shop.__shop` has the open `ironworks` Shop record; `empyre.__shop` has its town-menu binding.
- [x] `shop.__shop_item` has `cannons` and `cannonballs`.
- [x] `shop.__shop_storage` has both stock rows at 0 (`zoid6.json` starting stock is 0).
- [x] `ironworks_bank` exists at 0.
- [ ] Starting stock is 0: `ironworks.start_cannons` and `start_cannonballs` in zoid6.json are 0. Set them,
      or restock from the Iron Works menu as a sysop.

- [x] Dropped legacy `empyre.__ironworks` and `empyre.__ironworks_shop` on zoid6 in one transaction. Their rows matched the shared Shop model: stock 0 and 0, owner null. Backed up first to `backups/zoid6-ironworks-pre-drop.sql` and `backups/zoid6-ironworks-schema-pre-drop.sql` (not committed). `--startup` still passes.

## Direct run

- [x] `empyre ironworks` runs the Iron Works directly, as `town` and `dock` do. `src/empyre/ironworks.py` sets the
      bottom bar and runs the menu. It is a subcommand (`SUBCOMMANDS`), not a default module, so a plain run is unchanged.
- [ ] Check `empyre ironworks` in a connected session.
