# empyre ironworks main menu choices

Prompt: `iron works [BSLO?X]` with `(X)` shown as the default leave key. `?` and KEY_F1 show the same help.

## Done

- [x] `?` is a listed choice in the Iron Works prompt (`choice_letters` includes `?`). (string_menu.py)
- [x] `?` and KEY_F1 both run `show_help` (the prompt's `help=show_help`, and the `?` branch). (test_shop_help_keys.py)
- [x] the `O` (office) choice runs through `run_office`, one layer over bbsengine6's `shop.office`. (c884f1f)
- [x] `shop.office` runs: `buildargs` returns None; the `lib` NameError that made `runmodule` return False is gone. (bbsengine6 87350a8)
- [x] the `runmodule` call goes to `empyre.lib` directly with `packagename='bbsengine6'`; the town wrapper is not used. (95afc66)
- [x] a refusal prints the reason from the module check, not only a generic line. (c884f1f)

## Open

- [ ] the default leave key shown in parentheses on every `io.inputchoice()` call (`iron works [BSL?O(X)]`). Only the Iron Works prompt does this today.
- [ ] add the "default choice in parens" option to `io.inputchoice()`, maintaining backward compatibility (bbsengine6). Decide whether the parens come from `io.inputchoice` or the caller first.
- [ ] live check (jam): `O` runs the office for a sysop and for the owner; a non-owner is refused with the reason.

## Related

- `ironworks-colorizing.md`: the prompt colours.
- `help-keys-question-mark-and-f1.md`: the help keys and the F1=Help bar.
