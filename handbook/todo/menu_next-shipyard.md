# Shipyard menu -> menu_next (done)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. `read_menu(mode="key")` enforces this: X and Q are always protected.

Source: `src/empyre/shipyard.py`.

## Done

- Options built by `shipyard_menu_options`: `B` (build) and `X` (exit, alias `Q`). The prompt lists the keys from the same options.
- B's build attempt ends the menu after one try, as before.
- Three crashes on the B path were fixed first (commit a153a67): the capacity constant import, the price read, and the cost message.

## Open

- [ ] The `help()` text lists `[R]` recruit and `[E]` exports, which the menu does not accept. Those lines describe options that do not exist. Remove them, or implement them, in a separate change.
- [ ] `T` and `S` are commented out in the loop. Left as they were.
