# Shop: L (list), ? help with an F1 bottom-bar hint, and the office submenu

Status: building.

## Decisions (from the user)

- The shop's `V` becomes `L` (List). It is open to every player.
- `L` shows the stock per item, with the price the player pays before the count: item, sell price, count.
- The owner line and the accounting log are removed from `L`. The accounting log moves to the office.
- `?` is in the shop's option list. `?` and `F1` open the same help text.
- The shop adds an `F1=Help` bottom-bar fragment on entry and removes it on exit. The office inherits it; no duplicate.
- Office (`O`) is a submenu of the shop, shown to a sysop or the owner. It holds `R` (restock, sysop only), `L` (accounting
  log, sysop and owner), `I` (detailed inventory, sysop and owner), and `X` (back to the shop).

## Steps (tests first, one commit per step)

- [x] 1 `L` replaces `V`: open to every player; rows show item, sell price, count; no buy-back price, owner, or ledger.
- [x] 2 `?` is in the option list, and `?` and `F1` show the same help text.
- [ ] 3 `F1=Help` bottom-bar fragment added on shop entry and removed on exit; the office does not add its own.
- [ ] 4 Office submenu `O` with `R`, `L`, `I`, `X`; access decided before any figure is read.
- [ ] 5 Accounting log lives in the office's `L`; detailed inventory `I` shows buy-back price, buy ratio, count, and the
      shop's coin balance (sysop and owner).

## Notes

- Count is the last column of a row where the player sees the price too; the sell price comes before the count.
