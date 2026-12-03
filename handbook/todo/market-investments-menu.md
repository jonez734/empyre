# Market and investments menus -> menu_next (done, not committed)

Sources: `src/empyre/market.py` and `src/empyre/investments.py`.

## Done

- Both menus read through `read_menu(mode="key")` with `reader=io.inputchoice`, with `state=player` and `help=` set.
- Exit is `X`, with `Q` as its alias. `Y` shows "Your stats" and calls `player.status()`.
- Market: trades keyed by the first letter of the resource (G, L, H, T, S), via `market_menu_options`. Shared `TRADES` list is used by the menu and `markethelp`.
- Investments: priced resources keyed by position (A, B, C...), via `investment_menu_options`. Keys are index-based, as before.
- Both refuse an item keyed `X` with `ValueError` at build time.
- The duplicate `player` kwarg bug (`TypeError: ... multiple values for keyword argument 'player'`) is gone: `player` reaches the menu only through `state=`.

## Decisions (owner)

- Exit moves from `Q` to `X`, with `Q` as its alias.
- An option keyed `X` fails at build time (`ValueError`), not silently skipped.
- `Y` is kept as an option labelled "Your stats".

## Tests

- `src/tests/test_investments_menu_options.py`, `src/tests/test_market_menu_options.py`: option shape, `X` exit with `Q` alias, `Y` stats, `X` clash refused, key mode, no `inputchar` loop.
- `src/tests/test_market.py`: input now driven through `io.inputchoice`. Unknown key is `Z` (was `X`, which is now the exit). Heading expects "coin exchange".

## Open

- [ ] Verify the `Q` alias and `?`/F1 help on a live terminal (see `menu-help-f1.md`).
