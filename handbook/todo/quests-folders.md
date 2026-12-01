# Quests: one folder per menu item (done; wheel check open)

Quests are a sibling package under `src/empyre/quests/`, like `town/`. Each quest is a folder.

## Layout

- `<quest>/description.md` always: the setup, never the outcome. Taken from the first paragraph of the archive text, or from the port's intro for the three runnable quests.
- `<quest>/success.md` where the archive has a win text.
- `<quest>/fail.md` only for zircon (the archive's `zircon-lose`). Other quests have no archive fail text; the menu shows "Quest Incomplete." for them.
- `<quest>/main.py` for each runnable quest. It has the skeleton contract (`init`, `access`, `buildargs`, `main`).
- `roll.py` is the shared success roll: a spec of `dice` as `[(sides, count), ...]` and a `win_at_or_below` threshold, rolled with `util.diceroll`. `attempt()` rolls and then gives a sysop a prompt to override the result. `win_probability()` gives the exact chance from the spec.
- `reward.py` is the shared reward path: `grant(args, player, resource, amount, description)`. Coins go through `bank.BankService`; other resources are player attributes.
- `text.py` is the loader: `read(quest, part)` for `description`, `success`, `fail`. It returns None for a missing part.
- All nine quests have a callback and are runnable: raidpiratecamp, hauntedcave, rescuemaidensister, questofgods, evilcult, islandofspice, birdcity, mountainsideship, zircon.

## Success rolls (archive)

- Quests 1-8 use the archive gate (`mdl.emp.delx3.txt:50419`): `int(rnd*20)+1 > 5` fails, so a d20 won on 1-5, which is 25%.
- Zircon (`mdl.emp.delx3.txt:50580-50805`): a gift roll of d40 wins on 1-18 (9/20). A loss rolls for enrage on d30, 1-4 (2/15). Enraged takes 2000 acres, 9000 gold, 4 nobles and 600 serfs, with the archive's floors. Otherwise Zircon "can't see you now" and nothing is taken.
- Zircon gifts: three tiers of a d5 each (a face may be nothing), then three extra gifts: 2 more turns (3/20), 10 tons of exports (3/20), a dragon (3/50).
- "2 more turns" is `turncount - 2`, floored at 0. The archive's `x(29)-2` is unfloored; the floor is a port guard.
- A sysop override applies to every quest's roll, for debugging.

## Decisions (owner)

- Quest folders are named after the menu title: `rescuemaidensister` (the menu's `rescuemaindenssister` typo is fixed).
- Quest 4 (`questofgods`) grants 30,000 bushels of grain, as the code in `delx3.txt:50530` does. The narrative in `win4.txt` says 40,000; the code wins.
- Quest 6 (`islandofspice`) grants 20 tons of spice, as the code in `delx3.txt:50550` does. The narrative in `win6.txt` and `quest payoffs.txt` say 40; the code wins.
- Quests have no losses beyond Zircon's. The archive lists none, so none is invented.
- Zircon's gift table follows the archive, not the earlier port table.
- Old `data/quest-*.txt` files are deleted now that the loader passes its tests.
- Empyre uses `util.diceroll` for every integer draw, through `empyre/dice.py` (`die`, `between`, `fraction`). The archive's continuous `rnd(1)` is approximated by `fraction_of_one()`, a 1/1000-step roll.

## Done

- Folders, markdown and generator: `scripts/quest-text-from-archive.py` (4df4ff3).
- Logic moved into folders; table is module-level `QUESTS` (bcdeff7).
- Loader and rewired `quest_run`, driven through the real menu (7aebbde).
- Packaging glob `quests/*/*.md` (b23db0f). The glob matches all 18 files.
- Old text files deleted (b23db0f).
- Suite: 877 passed, 2 skipped, 1 xfailed.

## Open

- [ ] Wheel check (step 8). The sandbox denied creating the build directory, so the wheel was not built or inspected. Run `make build` on a machine that can write `dist/`, then confirm the wheel lists `empyre/quests/*/*.md`.
- [ ] Content: `raidpiratecamp` success text is the full archive narrative; its description repeats the opening. Acceptable, but could be trimmed.
- [ ] Owner to confirm: quest 4 grain (30,000 code vs 40,000 narrative) and quest 6 spice (20 tons code vs 40 narrative). Both follow the code for now.
