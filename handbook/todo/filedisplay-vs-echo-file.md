# filedisplay() vs io.echo_file() (research, open items)

## Differences

| | `util.filedisplay(res, **kw)` | `io.echo_file(path, page_size, raw, wordwrap, end)` |
|---|---|---|
| Input | file object (`read()`) | path string |
| How it reads | whole file into memory, then written to a temp file and echoed from there | line by line from the path |
| Temp file | yes, deleted in `finally` | no |
| Paging | `more=True` (default): 20-line pages; `more=False`: none and echoes `{/all}{f6}` | `page_size`: 0 means none; pages with a bare `input("More?")` |
| Wrapping | hard-coded `wordwrap=False` | caller's `wordwrap` (default True) |
| `width` kwarg | read, but never used (dead) | not a parameter |

## Status (updated)

- empyre no longer uses `filedisplay` in code once `instructions-echo-file.md` lands. Quests already use `echo_file`.
- `echo_file` no longer pages with `input()`. Its pager reads keys with `getch` (see
  `bbsengine6/py/src/bbsengine6/io/echo.py`, `_pager_getch`). The earlier note about `input()` is out of date.
- Remaining items are tracked in the plans:
  - `bbsengine6/handbook/todo/echo-file-file-objects.md` (`echo_file` accepts a file object)
  - `bbsengine6/handbook/todo/filedisplay-deprecation.md` (`filedisplay` becomes an alias)
  - `handbook/todo/more-prompt.md` (bell and wrap on the More prompt)
- Unverified on a live terminal: the More prompt's bell and wrap (see `more-prompt.md`).
