# Ship unload: availability message and clamp order (done)

Source: `src/empyre/ship/unload.py`, `main`.

## Today

- The check `if amount > manifestentryvalue` runs before `if manifestentryvalue < 0: manifestentryvalue = 0`. So a negative manifest value is compared as-is, and the availability message can show a negative count.
- The message reads `This ship has {pluralize(manifestentryvalue, **playerres)}`, but this is a message about what the ship holds, so a negative value is wrong to show.
- Untested: nothing drives this path.

## Plan

1. Failing test: a manifest value of -3 is treated as 0 when shown and when comparing; the message never shows a negative count.
2. Clamp before the comparison (move the `< 0` clamp above the `>` check), so the order is correct.
3. Full suite; commit; pointer bump.

## Depends on

- ship-load-unload-characterise.md (the test harness for this path).

## Also found (characterisation)

- Absent resource crashes: `unload.py` reads `manifestentry["value"]` before the not-on-board check, so the `You do not have any ... on board` message is unreachable. Strict xfail in `test_ship_load_unload_characterise.py`. Fix here, with the clamp order.

## Done

- Presence check moved before the entry read: an absent resource prints `You do not have any ... on board.` and returns, and is no longer added to the manifest. Previously it raised `TypeError`.
- The negative-count clamp moved above the amount prompt and comparison, so a corrupt negative entry is shown as zero and cannot be offered or compared as-is.
- Tests: `src/tests/test_ship_unload_clamp.py`. The strict xfail in `test_ship_load_unload_characterise.py` is removed, since the case now passes.
