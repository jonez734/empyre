# Iron Works: restock by buying from players

Status: built. The buy-back is on the Iron Works menu as `S` (`ironworks_menu.py`), and the sale logic is in `cannonball_db.sell_to_ironworks`. The trigger is still open.

## Rule

- The Iron Works pays a player less than retail: `ironworks.buy_cannon_price` in zoid6.json (default 25, retail 50) and
  `buy_cannonball_price` (default 1, retail 2). A configured price at or above retail falls back to the default.
- A player sells `N` items. `ironworks_bank` pays the player `N * buy price`, and the Iron Works stock rises by `N`.
- Refused, with nothing changed, when the player does not hold `N`, or the shop's account cannot pay the total.
- The shop buys only what its own coins can pay for.

## Built

- [x] Buy prices from config, under retail (`ironworks.buy_price`).
- [x] `sell_to_ironworks`: checks the player's holdings and the shop's coins, pays the player from `ironworks_bank`,
      moves the items into stock. Refunds the shop if the player's credit is refused.
- [x] Tests against `zoid6test`: sale pays the buy price; shop cannot overpay; player cannot sell more than held.

## To build

- [x] Restock entry on the Iron Works menu: option `S` lets any player sell cannons or cannonballs to the shop (`ironworks_menu.py`).
- [x] The buy price is shown when a player chooses `S`. The shop's coins are not yet shown.
- [ ] Show the shop's coin balance on the screen, so a player sees whether it can pay.
- [ ] Live check in a connected session.

## Open

- [ ] Whether a player sells to the shop only when stock is low (the user's phrase "when it is time for a restock").
      Decide the trigger: a player-initiated sale at any time, or only when the stock is under a threshold.
- [x] The sysop's restock (`R`, no coins) remains, alongside the player buy-back (`S`). Both are on the menu.
