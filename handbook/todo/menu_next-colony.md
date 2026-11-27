# Colony menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/colony/main.py`.

## Today

- Keys `C 1 2 3 4`, default `C`. `C` continues and ends the loop. `1` grain, `2` serfs, `3` nobles, `4` navigators; each only echoes its name today.
- No exit other than `C`.

## Decision (made)

- `C` continues and leaves the loop. `X` also exits (owner decision: "allow X for exiting colony").
- `Q` is an alias of `X`.

## Steps

1. Transcripts for `C`, `1`-`4`, `X`, `Q`, and an unknown key before conversion.
2. Characterisation tests; failing tests for the option shape, with `X` as exit.
3. Convert; compare transcripts; full suite; commit; pointer bump.
