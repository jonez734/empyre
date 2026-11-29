# Menus: pass help= so F1 and ? show help (not started)

Source: `src/empyre/ship/main.py`, `src/empyre/shipyard.py`, and any other `read_menu` caller without `help=`.

## Today

- menu_next's `read_menu(mode="key")` shows help on F1 (`KEY_F1` maps to `KEY_HELP` in `io/inputchoice.py:62`) only when `help=` is set. This is read from the code. It is not yet confirmed on a live terminal.
- Ship's `read_menu` call (`ship/main.py`) and shipyard's (`shipyard.py`) pass no `help=`. F1 does nothing there. Shipyard's `?` is not an option at all.
- Town, juicebar, colony, island, and dock pass `help=`.

## Plan

1. Give ship and shipyard a help function that prints their options from the same `MenuOption`s the menu uses, so help cannot drift.
2. Add `help=` and the `?` option where the menu offers `?` (quests already does; others follow the combat pattern).
3. Failing test: calling `read_menu` for ship and shipyard passes a non-None `help`.
4. Live check: a PTY test sends the F1 escape sequence (`ESC O P`) and asserts the help text appears. This is the only proof F1 works end to end.
5. Full suite; commit; pointer bump.

## Open

- [ ] Write the PTY F1 test (step 4). Needs the sandbox PTY harness used by the town and main menu tests.
