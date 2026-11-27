# Town menu -> menu_next (converted; X is the exit and E is Train Serfs, done)

> Rule: `X` is the exit and `Q` is its alias. No other option uses either key. Until `menu_next` always protects both (a bbsengine6 change, deferred), this is kept by convention in empyre.

Source: `src/empyre/town/main.py`.

## Today

- Converted in `0675a3d`. Keys: `C L P R T X Y`, exit `Q`. Read with `read_menu(mode="key")` and `protected=("Q",)`.
- `X` is "Train Serfs to Soldiers". That breaks the rule: `X` must be the exit.
- Transcripts for every key are byte-identical before and after `0675a3d`.

## Follow-up

1. Move Train Serfs from `X` to `E` (decided: E for enlist). Update `TOWN_MENU`, the `--choice` help text, and the tests.
2. Drop `protected=("Q",)`. The menu uses the default, with `X` as the exit and `Q` as its alias, as the main menu does.
3. Re-record the transcripts. They will differ in the prompt (`town [(X)CLPRTEY]`-style) and the key rows. Explain each difference; do not claim byte-identical.
4. Full empyre suite, then commit, then the meta-repo pointer bump.

## Open

- [ ] Follow-up steps 1-4 above.
