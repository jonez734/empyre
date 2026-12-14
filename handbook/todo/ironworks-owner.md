# Iron Works: owner

> Updated: the Iron Works shop record is written by the `ironworks` install step through `ensure_town_shop` (and bbsengine6 `ensure_shop`), not by `ensure_shop_record` in `install_objects`, which was removed in 4d5bde4.

Status: built on the shop model and live on zoid6. Null by default.

## Design

- [x] The owner is `empyre.__shop.ownermoniker` for the `ironworks` shop: citext referencing `empyre.__player`
      (`on delete set null`), null by default. Stored once, on the shop record, not per stock item. (Originally a one-row `__ironworks_shop` table; replaced by the shop model.)
- [x] The `ironworks` shop record is created by `ensure_shop_record` in `install_objects`, with a null owner.
- [x] `set_owner`: sysop only. The player must exist. A non-sysop is refused; an unknown player is refused by the check
      and the foreign key, with no change.

## Open

- [x] Live: `empyre --install` and `--startup` pass on zoid6; the `ironworks` record exists with a null owner.
- [ ] What the owner does: a share of the shop's takings, a say in prices, or nothing yet. Not decided.
- [ ] Whether the owner may restock or set prices (sysop-only for now).
