# Iron Works: players buy and sell Iron Works items to each other

Status: saved for later (user request). Direct player-to-player listings are not built. This does not refer to players buying
from or selling to the Iron Works Shop; those Shop transactions are implemented.

Depends on: `ironworks-inventory.md` (stock, sysop restock, sold-out refusal), built.

## Why it is saved

The Iron Works sells from its own stock. Players trading items with each other is a second market, and it needs
price rules decided first.

## To decide

- [ ] Price rule: a fixed price per item (the shop's price), or a price each seller sets.
- [ ] Where a player's listing lives: a row per listing, or an offer the other player accepts.
- [ ] Whether a player may sell items they bought from the shop only, or any item they hold.
- [ ] Whether a sale to another player pays the Iron Works a fee, and where that fee is kept.

## To build (after the rules are decided)

- [ ] Listing and accepting an offer, both in one transaction with the coin movement through the bank.
- [ ] Player-to-player transfer refuses when the buyer lacks coins or the seller lacks stock, with no change to either.
- [ ] Coins move between the two players' bank accounts through the bank's transfer path, not the shop account.
- [ ] A listing can be withdrawn by its seller, with no coins or stock moved.
- [ ] Tests against `zoid6test`, with scratch players, removed afterwards.

## Notes

- Player-held cannons and cannonballs are the player's stock (`resources`). Iron Works Shop stock is
  `shop.__shop_storage` (shop `ironworks`). A future player-to-player market must define its own listing/offer model and must
  not bypass the existing Shop's stock or Bank transaction rules.
- Ownership of the trade depends on the security-definer decision: a trade that moves another player's stock may need
  a definer function. Not decided.
