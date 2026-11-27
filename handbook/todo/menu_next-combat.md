# Combat menu -> menu_next (converted in e8e90fe; follow-up pending)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/combat/main.py`. Menu rows are in `MENU`.

## Today

- Converted in `e8e90fe`. Keys `1-5` attack, `6` and `Q` cease fighting, `?` is help. Read with `protected=("Q",)`.
- Transcripts for every key are byte-identical before and after `e8e90fe`.
- The "Not Yet Implemented" message is removed (owner decision).

## Follow-up

1. Drop `protected=("Q",)`. Exit is `X`, with `Q` and `6` as aliases of it.
2. The `?` help option stays as it is.
3. Re-record transcripts; explain each difference (the exit key shown changes, if it does).
4. Full empyre suite, then commit, then the meta-repo pointer bump.

## Open

- [ ] Follow-up steps 1-4 above.
