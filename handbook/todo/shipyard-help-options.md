# Shipyard: help lists options the menu does not accept (not started)

Source: `src/empyre/shipyard.py`, the `help()` function.

## Today

- `help()` prints `[R] Recruit navigator` and `[E] Exports`. The menu (`shipyard_menu_options`) offers only `B` (build) and `X` (exit, alias `Q`), so pressing `R` or `E` does nothing.
- `help()` also prints commented-out `[S] Ships` and `[T] Trade Shipyards` lines, left from the old loop.

## Plan

- Decide with the owner whether `R` and `E` exist in the shipyard at all.
  - If they do not, delete their lines from `help()` and the commented `S`/`T` lines.
  - If they do, add them as `MenuOption`s in `shipyard_menu_options` with real bodies, with tests first.
- Either way, the help text and the prompt must come from the same options, so they cannot drift again.

## Steps

1. Owner decision on `R` and `E`.
2. Failing test: the help text lists exactly the keys `shipyard_menu_options` offers.
3. Change `help()` (or add the options) to match; full suite; commit; pointer bump.

## Open

- [ ] Owner decision on `R` (navigator recruit, see dock-recruit-navigator.md) and `E` (exports).
