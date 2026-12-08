# Iron Works: menu_next menu

Status: built. Key I in the town opens the Iron Works menu.

## Options

- [x] C  Buy cannons (retail `town.cannon_price`, default 50).
- [x] B  Buy cannonballs (retail `town.cannonball_price`, default 2).
- [x] S  Sell cannons or cannonballs to the Iron Works at its buy price (`town.ironworks.buy_*_price`).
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
