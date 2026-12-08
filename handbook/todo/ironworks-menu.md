# Iron Works: menu_next menu

Status: built. Key I in the town opens the Iron Works menu.

## Options

- [x] C  Buy cannons (retail `ironworks.cannon_price` in zoid6.json, default 50).
- [x] B  Buy cannonballs (retail `ironworks.cannonball_price` in zoid6.json, default 2).
- [x] S  Sell cannons or cannonballs to the Iron Works at its buy price (`ironworks.buy_*_price` in zoid6.json).
- [x] R  Restock (sysop only; `MenuOption.sysop_only`, and the option is left out for everyone else).
- [x] X  Leave the Iron Works (Q as an alias).

## Built on

- `bbsengine6.menu_next`: `MenuOption` and `read_menu`, the same pattern as the town menu.
- `town/ironworks_menu.py`: the option table and the screens. `town/ironworks_screen.py`: the loop.
- Tests: `test_ironworks_menu.py` (option keys, labels, sysop visibility, table matches options).

## Checked

- [x] Full suite passes.
- [x] The loop exits on X.
- [x] A cannon purchase through the menu option, against `zoid6test`: stock falls, the player is credited, the
      coins move to `ironworks_bank`.

## Open

- [ ] Live check in a connected session (help text, prompts, and the sysop restock path).
- [ ] Restock trigger for player sales (see `ironworks-restock.md`).

## Live state on zoid6 (after `empyre --install`)

- [x] `empyre --install` passes; `--startup` reports ok.
- [x] The shop stock in `empyre.__shop_storage` for `ironworks` has rows `cannons` 0 and `cannonballs` 0.
- [x] `ironworks_bank` exists at 0.
- [ ] Starting stock is 0: `ironworks.start_cannons` and `start_cannonballs` in zoid6.json are 0. Set them,
      or restock from the Iron Works menu as a sysop.

## Live state on zoid6 (shop model, after `empyre --install`)

- [x] `empyre --install` and `--startup` pass on zoid6.
- [x] `empyre.__shop` has the `ironworks` record: open, no owner.
- [x] `empyre.__shop_item` has `cannons` and `cannonballs`.
- [x] `empyre.__shop_storage` has both stock rows at 0 (`zoid6.json` starting stock is 0).
- [x] `ironworks_bank` exists at 0.
- [ ] Set `ironworks.start_cannons` / `start_cannonballs` in `zoid6.json`, or restock as a sysop.
- [x] Dropped `empyre.__ironworks` and `empyre.__ironworks_shop` on zoid6 (in one transaction). Their rows matched the shop model: stock 0 and 0, owner null. Backed up first to `backups/zoid6-ironworks-pre-drop.sql` and `backups/zoid6-ironworks-schema-pre-drop.sql` (not committed). `--startup` still passes.

## Direct run

- [x] `empyre ironworks` runs the Iron Works directly, as `town` and `dock` do. `src/empyre/ironworks.py` sets the
      bottom bar and runs the menu. It is a subcommand (`SUBCOMMANDS`), not a default module, so a plain run is unchanged.
- [ ] Check `empyre ironworks` in a connected session.
