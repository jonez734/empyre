# Dock menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/dock.py`, the `io.inputchar` loop in `main()`.

## Today

- Keys `S T Q X`, default `X`. `X` and `Q` both exit. `X` is already the exit, as the help shows.

## Plan

- Already follows the rule. Convert with `X` as exit and `Q` as alias; no override.
- `T` (Trade) and `S` (Ship) are the options; check that each still dispatches.

## Steps

1. Transcripts for `S`, `T`, `X`, `Q`, and an unknown key before conversion.
2. Characterisation tests; convert; compare; full suite; commit; pointer bump.
