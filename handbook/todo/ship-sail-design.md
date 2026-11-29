# Ship sail: module is a stub (blocked on owner decision)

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
