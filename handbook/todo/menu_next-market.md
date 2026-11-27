# Market menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/market.py`, the `io.inputchar` loop.

## Today

- Keys are built from resource names (first letter, uppercased), plus `Y`, `Q`, and `?`. Default `Q`.
- Exit is `Q` today.

## Plan

- Exit moves from `Q` to `X`, with `Q` as its alias. `?` is help.
- Risk: a resource whose name starts with `X` would claim the exit key. Decide before converting: reserve `X` (skip such an item, with a logged warning), or fail at build time. Recommended: fail at build time, so the problem shows in tests.

## Steps

1. Transcripts for each item key, `Y`, `Q`, `?`, and an unknown key before conversion.
2. Characterisation tests; a test that an item named with `X` is refused or skipped (per the decision above).
3. Convert; compare; full suite; commit; pointer bump.

## Open

- [ ] Decide: fail at build time, or skip the `X` item with a warning.
