# Two prices for one item: documented, both kept

Status: done. Decided with the user: keep both, and document the difference.

- [x] Document the shop price (fixed) and the market menu price (scaled) in `bbsengine6/handbook/specs/shop.md`, section "Prices".
- [x] State that buy-back (`buyprice`) is half the shop price, and that a sysop restock charges `buyprice` to the shop's account.
- [x] State that the API reports the scaled price for the caller, not the shop's fixed price.
- [x] Restock is not a purchase and is never scaled (in the spec).
