# Market and investments menus -> menu_next (not started)

Sources: `src/empyre/market.py` and `src/empyre/investments.py`.

## Today

- Both still read `io.inputchar` and use `Q` as the exit. Neither has been converted.
- Market keys are built from resource names (first letter, uppercased), plus `Y`, `Q`, and `?`.
- Investments keys are built from investment options (first letter, uppercased), plus `Y`, `Q`, and `?`.

## Decisions already made (owner)

- Exit moves from `Q` to `X`, with `Q` as its alias.
- An option whose key would be `X` must fail at build time (raise `ValueError`), so the clash shows in tests. Not silently skipped.

## Plan

1. Characterisation tests: each item key, `Y`, `Q`, `?`, and an unknown key, before conversion.
2. Failing test: an item named with `X` raises at build time.
3. Failing test: the option shape, with `X` as exit and `Q` as alias, and the prompt built from the options.
4. Convert each menu, following the island/dock/juicebar pattern; commit each menu separately.
5. Full suite; pointer bump.

## Open

- [ ] Confirm what `Y` does in market and investments before converting. It may be a help or a status action, which affects whether it becomes an option.
