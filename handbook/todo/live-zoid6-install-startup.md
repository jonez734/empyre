# Run empyre --install and --startup on live zoid6

Status: open, needs a sysop (`jam`). The operator account `opencode` is not a superuser and cannot run these.

Why: the shop checks, the shared shop record, the currency column and the owner move are committed, but the live database
has not been checked by a sysop run since. The owner column is already dropped on live `zoid6` (see
`empyre/handbook/todo` history and commit `38cb664`).

- [ ] Take a backup of the `empyre`, `shop` and `bank` schemas before the run.
- [ ] Run `empyre --install` as `jam` against `zoid6`. Confirm it finishes without error.
- [ ] Run `empyre --startup` as `jam` against `zoid6`. Confirm the shop checks pass:
  - the `ironworks` record in `shop.__shop` with `ironworks_bank`
  - the `ironworks` row in `empyre.__shop`
  - the `ledger` and `currency` checks
  - the `shop.shop` view
- [ ] Confirm the views are owned by `zoid6` after startup (`engine.folder`, `engine.session`, `bank.account`,
  `bank.transaction`, `shop.shop`).
- [ ] Confirm the install does not write `ownermoniker` to `empyre.__shop` (the column is gone).
- [ ] Record the result here, with the date.

Depends on: `live-zoid6-drop-views.md` for the view recreate. Run that first, or startup will not pick up the new
`shopmoniker` column in `bank.transaction`.
