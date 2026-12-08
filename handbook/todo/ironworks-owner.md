# Iron Works: owner

Status: built on zoid6test. Null by default.

## Design

- [x] One-row table `empyre.__ironworks_shop`: `id` fixed at 1 (check), `owner` citext referencing `empyre.__player`
      (`on delete set null`), null by default. The owner is stored once, not per stock item.
- [x] Created by the install (`CLASSES`, `ironworks.sql`) and seeded with a null owner.
- [x] `set_owner`: sysop only. The player must exist. A non-sysop is refused; an unknown player is refused by the check
      and the foreign key, with no change.

## Open

- [ ] Live: run `empyre --install` on zoid6 so the table is created, then confirm the owner is null.
- [ ] What the owner does: a share of the shop's takings, a say in prices, or nothing yet. Not decided.
- [ ] Whether the owner may restock or set prices (sysop-only for now).
