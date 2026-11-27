# Town menu -> menu_next (converted, 0675a3d)

Source: `src/empyre/town/main.py`, the `io.inputchoice` loop in `main()`.

## Today

- Options: `C L P R T X Y`, each dispatched to a module (or `playerstatus.main` for `Y`), plus `Q`
  to return. `J`, `S`, `U`, `W` are commented out.
- The exit is `Q`, and `X` is "Train Serfs to Soldiers", a real option.
- Each row is drawn by `townhelp()` from the same table the loop uses; `menu()` prints the `Q` row.
- Each option is dispatched with `func(args, **kwargs)` or `lib.runmodule(...)`, and only offered when
  `lib.checkmodule` passes.

## Decision (made)

Key mode protects `X` as the exit, which would take `X` from "Train Serfs". So the town menu passes
`protected=("Q",)`, keeping `Q` as the exit and `X` as a normal option. No hotkey changes for players.

## Steps (same method as the main menu, `d5f76f9`)

1. Transcripts for every key (`C L P R T X Y`, `Q`, an unknown key) before conversion, via the
   `record_keys.py` method, adapted for the town driver.
2. Characterisation pty tests, passing on the current code.
3. Failing tests for the `MenuOption` shape, with `protected=("Q",)`.
4. Convert; the rows come from the same table as the options; each module is gated by `checkmodule`.
5. Compare transcripts byte for byte; explain any difference.
6. Full suite; commit.

## Done

- Converted in `0675a3d`. Transcripts for every key are byte-identical before and after.
- The prompt keeps its old markup (`town [(Q)CLPRTXY]: `), so it matches `io.inputchoice` exactly.
- Pty driver: `src/tests/drive_town.py`; nine characterisation tests and five option-shape tests.
