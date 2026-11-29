# Quests: one folder per menu item (done; wheel check open)

Quests are a sibling package under `src/empyre/quests/`, like `town/`. Each quest is a folder.

## Layout

- `<quest>/description.md` always: the setup, never the outcome. Taken from the first paragraph of the archive text, or from the port's intro for the three runnable quests.
- `<quest>/success.md` where the archive has a win text.
- `<quest>/fail.md` only for zircon (the archive's `zircon-lose`). Other quests have no archive fail text; the menu shows "Quest Incomplete." for them.
- `<quest>/main.py` for the three runnable quests: raidpiratecamp, hauntedcave, zircon. It has the skeleton contract (`init`, `access`, `buildargs`, `main`).
- `text.py` is the loader: `read(quest, part)` for `description`, `success`, `fail`. It returns None for a missing part.
- Only quests with a callback are runnable. The other six are listed as not yet available until they have logic.

## Decisions (owner)

- Quest folders are named after the menu title: `rescuemaidensister` (the menu's `rescuemaindenssister` typo is fixed).
- Quest 6 (`islandofspice`) grants 40 tons of spice when its logic is written. Its text is the archive's 40. The code has no reward yet, so nothing changes at runtime.
- Zircon's gift table stays in code, out of the markdown.
- Old `data/quest-*.txt` files are deleted now that the loader passes its tests.

## Done

- Folders, markdown and generator: `scripts/quest-text-from-archive.py` (4df4ff3).
- Logic moved into folders; table is module-level `QUESTS` (bcdeff7).
- Loader and rewired `quest_run`, driven through the real menu (7aebbde).
- Packaging glob `quests/*/*.md` (b23db0f). The glob matches all 18 files.
- Old text files deleted (b23db0f).
- Suite: 877 passed, 2 skipped, 1 xfailed.

## Open

- [ ] Wheel check (step 8). The sandbox denied creating the build directory, so the wheel was not built or inspected. Run `make build` on a machine that can write `dist/`, then confirm the wheel lists `empyre/quests/*/*.md`.
- [ ] Quest 6 reward: 40 tons of spice, to be written with its logic. `zircon.py` line-comment says 40; the code has none.
- [ ] Content: `raidpiratecamp` success text is the full archive narrative; its description repeats the opening. Acceptable, but could be trimmed.
- [ ] The six text-only quests have descriptions and success text but no logic. They stay disabled.
