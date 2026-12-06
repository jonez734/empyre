# More prompt: wrap fixed, notification bell off by default

Source: `bbsengine6/py/src/bbsengine6/io/echo.py` (`_pager_prompt`, `PAGER_PROMPT`, `echo_file`) and
`bbsengine6/py/src/bbsengine6/io/getch.py` (`_emit_notification_bell_once`).

## Reported

- The More prompt rings the bell about once a second.
- The prompt does not stay on a single line.

## Root causes (confirmed on a PTY)

- **Wrap:** `_pager_prompt` called `echo()`, which word-wraps to the terminal width by default. The prompt was 54
  characters, so at 40 columns it split across 2 or 3 rows. `_pager_erase` clears only the cursor's row, so the earlier
  rows stayed on screen and the redraws stacked. Fixed: the prompt is written with `wordwrap=False`, and shortened to
  `More: sp=next enter=line q=quit ?=help` (38 characters), which fits 40 columns. Keys are unchanged.
- **Bell:** the pager itself emits no bell. The notification bell was the only source. Mail notifications already show
  as `(*N)` in the bottombar (commit `42ed37d`), and `_emit_bell_for` emits nothing. The one remaining bell,
  `_emit_notification_bell_once`, had no callers in the source tree. Fixed: it is off by default, and turned on only by
  `set_notification_bell(True)`.

## Verified

- PTY at 80 and 40 columns, 6 s idle: the prompt stays on one row, with no `\r\n` splits in the redraw bytes.
- The bell count on the More prompt is 0 over 20 s idle, and 0 with the message service enabled and the unread count
  rising. The rising-count probe did not confirm that the notification poll ran (its helper failed to start), so
  the "bell off" result under mail is inferred from the code, not measured.
- Tests: `bbsengine6/py/tests/test_pager_prompt_line.py`, `bbsengine6/py/tests/test_notification_bell_off_by_default.py`.
  The bell, notify, and pager tests pass (54).
- bbsengine6 suite: 3636 passed, 25 failed. `comm` against the pre-change run shows one new failure,
  `test_bracketed_paste_is_one_paste_then_typing_continues`, which passes on three reruns, so it is flaky, not caused.
  The other 25 failures are pre-existing. Two modules do not collect (`test_integration_with_asimov.py`,
  `test_tcp_integration.py`).

## Open

- [ ] Confirm on a live terminal with a signed-in member and unread mail that no bell rings (the probe above did not
  run the notification poll).
- [ ] Remove the `{bel}` helper entirely once no caller needs it.
- [ ] Commit the bbsengine6 change, then bump the pointer. Nothing is committed yet.
