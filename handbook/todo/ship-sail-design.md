# Ship sail: module is a stub (decided: not yet, say so)

Source: `src/empyre/ship/sail.py`. Run by the ship menu's `S` key and by the selectship `s` key.

## Today

- `main` checks `player` and `ship`, echoes `sail` and a heading, and returns True. It does not move the ship, change its location, or change its status.
- The menu reports success, so "Sail" appears to work but does nothing.

## Decision needed (owner)

What does sailing do? Options to choose from:
- Move the ship's `location` (for example from `mainland` to another island), with a confirmation prompt.
- Set `status` to `sailing`, with a return time, and stop the ship from docking.
- Keep it as a stub and have the menu say "not yet implemented" instead of reporting success.

## Plan (after the decision)

1. Failing test for the chosen behaviour.
2. Implement; update the status shown in the menu and listbox; full suite; commit; pointer bump.

## Interim (no decision yet)

- [ ] The smallest honest change: make `sail.main` say the ship cannot sail yet, and return False so the menu does not report success. Needs owner agreement first.

## Decision (owner)

- "Not yet, say so": sail stays a stub. It prints `Sailing is not available yet.` and returns False. The ship's location and status are not changed.
- Two existing lifecycle tests asserted that sail returns True. They now assert False, since that was the false success report.

## Remaining gaps (not changed here)

- [ ] The ship menu's `S` branch discards the result of `runmodule`, so the False return reaches no one but the error line. Fine for now, since nothing reports success.
- [ ] The listbox `_sail_ship` (`lib.py`) returns `selected` regardless of the result, so the list closes as if sailing happened. Fix when the sail rules exist, or sooner if the list should stay open on refusal.
- [ ] Real sailing rules (location change, or a sailing status) are an owner decision still open.
