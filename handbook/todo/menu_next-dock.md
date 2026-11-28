# Dock menu -> menu_next (done)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. `read_menu(mode="key")` enforces this: X and Q are always protected.

Source: `src/empyre/dock.py`.

## Done

- Options `T`, `S`, `R`, and `X` (exit, alias `Q`), built by `dock_menu_options`. The prompt lists the keys from the same options.
- `R` (Recruit navigator) was accepted by the old loop but never shown. It is now offered on the prompt and in help. Its body is unchanged.

## Open (bug, not fixed by the conversion)

- [ ] `R` raises `TypeError` on every path that reaches the trade call: `libempyre.trade` takes one name argument, but the branch passes `"navigators"` twice, and `nav` is only defined in commented-out lines. Fix in its own commit, with tests.
