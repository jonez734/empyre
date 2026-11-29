# Dock: recruit navigator (R) raises TypeError (not started)

Source: `src/empyre/dock.py`, the `R` branch in `main()`'s `run` function.

## Today

- `R` is offered on the dock prompt and in help (added by the menu_next conversion, commit 41c91ff). Its body is unchanged from the old loop.
- The body raises `TypeError: trade() takes 3 positional arguments but 4 were given` on every path that reaches the trade call. Confirmed by driving `dock.main` with `R` on the committed code.
- Two faults in the body:
  - `libempyre.trade(args, player, "navigators", "navigators", **nav)` passes the name twice. `libempyre.trade` takes one name (`src/empyre/lib.py:283`).
  - `nav` is only defined in commented-out lines, so `util.pluralize(need, **nav)` raises `NameError` before the trade call.

## Plan

1. Write a failing test that drives `R` with `player.ships=2`, `player.navigators=1` and expects no exception.
2. Decide the intended behaviour with the owner: does recruiting take coins for each navigator, and what is the price (`navigators` resource has `price: 500`)?
3. Fix the two faults to match that behaviour. Reuse `player.getresource("navigators")` for `nav`.
4. Full suite; commit separately from the menu work; pointer bump.

## Open

- [ ] Owner decision: the recruit rule (price per navigator, and whether the player must have the coins).
