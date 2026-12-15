# empyre town: KEY_F1 does not show the "X" option

## Report

- In the town menu, pressing `KEY_F1` removes the `X` (Exit Town) option from the list.
- Pressing `?` in the town shows the `X` option always.
- The Iron Works shop menu is fine: `F1` and `?` both show help and keep `X`.

## What is verified (pty tests pass on this checkout)

- [x] `test_town_menu_pty.py::test_f1_in_the_town_keeps_x_to_leave`: `ESC O P` (`\x1bOP`) shows help, `[X] Exit Town`
      stays on screen, and `X` leaves.
- [x] `test_ironworks_pty.py`: `F1`, `?` and `X` in the Iron Works shop loop.
- [x] The bottom bar `F1=Help` is added and removed cleanly (`FragmentRegistry`).

These do not reproduce the report. The reporter's terminal differs from the pty driver.

## Code paths (read-only trace)

- The town passes `help=townhelp` into `menu_next.read_menu` (`town/main.py`).
- `read_menu` (key mode) builds `offered` from the options, always adds the protected `X`, and reads a key with
  `read_key(prompt, offered, default, help=help)`.
- `io.inputchoice` returns a plain key only if it is in `options`; `KEY_F1` and `KEY_HELP` run the help callback first
  and redraw the prompt.
- `?` is a listed option (`letter="?"`), so it is matched in `read_menu` and returned as a `Choice`.

Open question: whether the town's `?` choice path, or the redraw after help, rebuilds the option list without `X` on the
reporter's terminal.

## Steps

- [ ] Capture the raw bytes the reporter's terminal sends for F1: run `cat -v` in that terminal, press F1, record the
      sequence (`^[OP` or `^[[11~` or other).
- [ ] Add a town pty test that sends those exact bytes (and `\x1bOP` as well), then asserts the `[X] Exit Town` row is on
      screen and `X` still leaves.
- [ ] Add a town pty test for `?` that asserts `[X] Exit Town` stays on screen after the help and after the next key.
- [ ] If the terminal sends a sequence missing from `bbsengine6/py/src/bbsengine6/io/keymap.py`, add it there, with a
      keymap test.
- [ ] If the help redraw or the option list loses `X`, fix the town's help so it redraws the full menu (same options,
      same protected `X`). Do not change the Iron Works loop.
- [ ] Confirm the bottom bar still shows `F1=Help` after the fix.
- [ ] Run the town and Iron Works pty tests, and the empyre suite against `captures/baseline-ids.txt`.
- [ ] Manual check on the reporter's terminal: F1 and `?` in the town both keep `X`.

## Questions for the reporter

- Which terminal program is it, and does F1 print `^[OP` or `^[[11~` under `cat -v`?
- After `?`, does `[X] Exit Town` appear on the same screen the help appeared on, or only after the next key?
