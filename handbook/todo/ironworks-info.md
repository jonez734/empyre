# Iron Works: info screen (inventory and accounting)

Status: built and checked against zoid6test. Not yet checked in a connected session.

Sysops and the Iron Works owner get an info screen. It shows the current inventory and the shop's accounting log.
Everyone else is refused.

## Access

- [x] A sysop may view the info screen (`member.checkflag(args, "SYSOP")`).
- [x] The shop's owner (`empyre.__shop.ownermoniker` for `ironworks`) may view it.
- [x] Anyone else is refused, with no data read.
- [x] Access is decided before any figures are read.

## Contents

- [x] Inventory: each item's current count from `empyre.__shop_storage`, with the item name.
- [x] Owner: the owner's moniker, or "none".
- [x] Shop coins: the balance of `ironworks_bank`.
- [x] Accounting log: the `ironworks_bank` ledger (`bank.__transaction`), newest first, with date, type, amount, and
      description. Read with `bank.Transaction.get_history`.
- [x] A page size, with a "more" prompt, so a long log pages.

## Menu

- [x] Offered from the Iron Works menu as `V` (view info), only to sysops and the owner, as `MenuOption.sysop_only`
      or a visibility check.

## Tests (write first)

- [x] A sysop sees the screen; a non-sysop non-owner is refused and reads nothing.
- [x] The owner sees the screen.
- [x] The inventory lists both items with their counts.
- [x] The accounting log lists the shop's ledger rows, newest first.
- [x] A shop with no ledger rows shows an empty log, not an error.

## Built

- `town/ironworks_info.py`: `may_view`, `read_owner`, `read_inventory`, `read_ledger`, the renderers, and `main`.
  Access is decided before the inventory or ledger is read. The sysop is admitted with no read; anyone else must be
  the owner.
- `town/ironworks_menu.py`: option `V` (view), offered to a sysop or the owner. `run_option` runs the info screen for `V`.
- `town/ironworks_screen.py`: reads the owner once and passes it to the menu.
- Tests: `test_ironworks_info.py` (access, rendering, menu visibility, V dispatch).
- Checked on zoid6test: a real sale shows as `cannonball_sale` in the log, and the inventory falls from 50 to 47.

## Open

- [ ] Check the screen in a connected session (paging, the "more" prompt, and the menu's visibility for the owner).
