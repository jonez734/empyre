# Help keys: "?" and KEY_F1 for the Iron Works and the town main

Goal: in both menus, "?" is a listed option, KEY_F1 shows the same help, and a bottom bar fragment shows `F1=Help`
while the menu runs. Each menu keeps its own help text.

Related todos (not duplicated here):
- `ironworks-main-menu-show-question-mark-choice.md`: the Iron Works prompt wiring (this todo completes its F1 item).
- `ironworks-colorizing.md`: prompt colours.
- `bbsengine6/handbook/todo/getch-key-help.md`: the single name `getch` returns for F1. Open; this work does not depend on it.

## Decisions (settled)

- Each menu keeps its own help callback (Iron Works items; town options).
- "?" is a real, listed option in the town, shown with the other options.
- The bottom bar text matches exactly: `F1=Help`.
- The helper is generic and lives in bbsengine6 (`bbsengine6/py/src/bbsengine6/help_keys.py`). No game text in it.

## Done

### bbsengine6 (generic helper)

- [x] `help_keys.help_option(callback)`: a listed help option, key "?", label "Help", whose action calls the callback
      with the menu's keyword arguments. Read-only. (540326a)
- [x] `help_keys.HELP_KEYS = ("?", "KEY_F1")`, `HELP_FRAGMENT = "F1=Help"`.
- [x] `help_keys.add_help_fragment(registry)` / `remove_help_fragment(registry)`: register and remove the fragment on the
      bottom bar; registering twice is harmless. (540326a)
- [x] tests: `py/tests/test_help_keys.py` (9): no game names in code, the option key and label, the callback runs once,
      no writes or commits, the keys, the fragment text, add/remove, idempotent add.
- [x] mutation-checked: dropping "?" fails, drifting the fragment text fails, a write in the action fails.

### empyre: the town main (`src/empyre/town/main.py`)

- [x] `town_menu_options(run, quit_action, townhelp)`: the help option is listed (before X). Its callback is the menu's
      own `townhelp`.
- [x] `main()` registers the fragment on entry (`add_help_fragment()`) and removes it on exit (`remove_help_fragment()`).
- [x] KEY_F1: the read loop keeps `help=townhelp`, so F1 shows the same help as "?".
- [x] the option filter offers "?" and "X" without a town-target lookup. The lookup raised `KeyError: '?'` and stopped the
      town before its prompt; the pty tests caught it.
- [x] tests: `src/tests/test_town_help_keys.py` (6), and `test_town_menu_options.py` updated to the new option set
      (C L P R T E I Y ? X).
- [x] mutation-checked: no "?" option fails; fragment never removed fails.

### empyre: the Iron Works (`src/empyre/town/ironworks/string_menu.py`)

- [x] the F1=Help fragment comes from bbsengine6's `help_keys`; the local copy and its `_default_registry` / `_target`
      helpers are removed. The names `add_help_fragment`, `remove_help_fragment`, `HELP_FRAGMENT` are kept as re-exports,
      so existing tests still pass.
- [x] "?" still runs `show_help` through the same route as F1 (`help=show_help`).
- [x] tests: `src/tests/test_shop_help_keys.py` (4). `test_shop_help_fragment.py` still passes.

### Test expectations corrected (were stale, not caused by this change)

- [x] `test_ironworks_confirm.py::test_the_question_is_a_yes_or_no`: the prompt is `Confirm? [(Y)N]` (c4605eb). The test
      now checks `confirm?` and `(y)n`.
- [x] `test_town_menu_options.py`: the option set includes "?".

### Verification

- [x] `test_town_menu_pty.py` (9): the real town renders and dispatches every key.
- [x] empyre suite: 38 failures, none new against the baseline (`captures/baseline-ids.txt`).
- [x] bbsengine6 suite: unchanged at its 8 known failures.

## Open

### Live check (jam, by hand)

- [ ] In the town: "?" shows the town help and returns to the menu; F1 shows the same help.
- [ ] In the town: the bottom bar shows `F1=Help` while in the menu, and not after exit.
- [ ] In the Iron Works: "?" and F1 show the shop help; the prompt is `ironworks [BSL?O(X)]` or as the colourizing todo settles.

### Iron Works prompt (completes `ironworks-main-menu-show-question-mark-choice.md`)

- [ ] `choice_letters` includes "?"; confirm the prompt lists it the way the town does (listed, not hidden).
- [ ] Decide whether the default X is shown in parentheses in every `io.inputchoice` call (that todo's first item).

### Generic (bbsengine6)

- [ ] `getch`'s name for F1 (`KEY_HELP` vs `KEY_F1`): see `getch-key-help.md`. This work accepts both today.
- [ ] Other menus: paste `help_option` and `add_help_fragment` with their own callback, per the decisions above.

## Commits (one concern each, explicit paths, nothing pushed)

- bbsengine6 `540326a`: generic help helper and tests.
- empyre: town help option and fragment; Iron Works shared helper; test expectation corrections; this todo.
  Commit the empyre work as separate commits, with explicit paths, per the rule.
