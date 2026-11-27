# Island menu -> menu_next (not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/island/main.py`.

## Today

- Offered keys `S Q`, default `XQ`. The loop exits on `Q` or `X`, but `X` is not in the offered set, so the prompt and the exits disagree.

## Plan

- Exit is `X`, with `Q` as its alias. The prompt shows `X` as the exit key.
- `S` (set sail to mainland) is the only other option.

## Steps

1. Transcripts for `S`, `X`, `Q`, and an unknown key before conversion.
2. Characterisation tests; failing tests for the option shape.
3. Convert; compare transcripts; explain the prompt change; full suite; commit; pointer bump.
