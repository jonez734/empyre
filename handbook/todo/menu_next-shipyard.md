# Shipyard menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/shipyard.py`, the `io.inputchar` loop.

## Today

- Keys `B Q`, default `Q`. `B` builds a ship.

## Plan

- Exit moves from `Q` to `X`, with `Q` as its alias.

## Steps

1. Transcripts for `B`, `Q`, `X`, and an unknown key before conversion.
2. Characterisation tests; convert; compare; full suite; commit; pointer bump.
