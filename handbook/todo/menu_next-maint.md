# Maintenance menu -> menu_next (X is the exit: done; conversion to read_menu not started)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/maint/main.py`, the `io.inputchar` loop in `main()`.

## Today

- Keys: `X E L R S Y Q`, plus `D` and `P` in the handlers. Default empty. `Q` quits.
- `X` is "bbs credit / empyre coin exchange rate". Its handler only prints "not implemented", so it does nothing.

## Decision (made)

- Exchange rate moves from `X` to `C` (decided: C for credit).
- `X` becomes the exit, with `Q` as its alias.

## Steps

1. Transcripts for every key before conversion.
2. Characterisation tests on the current code.
3. Move the exchange rate to `C`; make `X` the exit with `Q` as alias; tests for `C` (prints the rate message) and `X`/`Q` (exit).
4. Convert the loop to `read_menu(mode="key")`, rows from the same table as the options.
5. Compare transcripts; explain differences; full suite; commit; pointer bump.

## Open

- [ ] Check `D`, `E`, `L`, `P`, `R`, `S`, `Y` still dispatch after conversion.

## Done

- `X` is the exit, `Q` is its alias, and the exchange rate is `C` (commit below). Key set `XCELRSYQ`, default `X`.
- Ten pty characterisation tests (`test_maint_menu_pty.py`).
- Transcripts for `L R S Y` and the others match before, once the row and prompt changes are mapped.
- `D` (Auto-Reset) is in the help but not in the key set, so it is refused with a bell. Pinned as it is.

## Found, not fixed

- Sysop "Your Stats" (`Y`) calls `libempyre.inputplayername`, which is defined in `empyre/player.py`, not `empyre/lib.py`.
  That raises AttributeError on HEAD and after this change. Fix: call the function from its module.
