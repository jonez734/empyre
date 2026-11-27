# Investments menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/investments.py`, the `io.inputchar` loop.

## Today

- Keys are built from investment options (first letter, uppercased), plus `Y`, `Q`, and `?`. Default `Q`.

## Plan

- Exit moves from `Q` to `X`, with `Q` as its alias. `?` is help.
- Same `X`-initial risk as market, with the same decision.

## Steps

1. Transcripts before conversion, as for market.
2. Characterisation tests; the `X`-initial test; convert; compare; full suite; commit; pointer bump.

## Open

- [ ] Same decision as market.
