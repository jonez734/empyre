# Iron Works: restock by buying from players

Status: core built (`9dc8505`, `fcec244`). The restock is not yet on the screen or live.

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

- [ ] Restock entry on the Iron Works screen: a player chooses the item and count to sell (open to every player, not
      only sysops).
- [ ] Show the buy price and the shop's coins on the screen, so a player sees whether the shop can pay.
- [ ] Live check in a connected session.

## Open

- [ ] Whether a player sells to the shop only when stock is low (the user's phrase "when it is time for a restock").
      Decide the trigger: a player-initiated sale at any time, or only when the stock is under a threshold.
- [ ] Whether the sysop's restock (`R`, no coins) remains, alongside the player buyback.
