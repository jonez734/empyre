# Island menu -> menu_next (not started)

Source: `src/empyre/island/main.py`, the `io.inputchar` loop in `main()`.

## Today

- Offered keys: `S Q`, but the default is `XQ`. `X` is used as a default and as an exit
  (`if ch == "Q" or ch == "X"`), yet `X` is not in the offered set.
- Help: `help()`, which prints `[S]et sail to mainland`.
- The loop exits on `Q` or `X` and returns `True`.

## Conflict to decide first

The offered keys and the accepted exit keys disagree: `X` exits, but is not offered. Key mode would
offer exactly the options given, so the conversion makes `X` the exit, with `Q` as an alias. That
changes the prompt from `[SQ]` to `[SX]`. Decide which is the exit before converting.

## Steps

1. Transcripts for `S`, `Q`, `X`, and an unknown key, before conversion.
2. Characterisation pty tests, passing on the current code.
3. Failing tests for the option shape.
4. Convert, compare transcripts, full suite, commit.

## Open

- [ ] Decide the exit key and whether `X` should appear in the prompt.
