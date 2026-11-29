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

## Consequences

- `filedisplay` is what `instructions.py` and the quest menu use. Keep it.
- Its paging goes through `echo_file`, whose only "More?" prompt is `input()`, the process stdin. The BBS terminal does not read keys that way. Not verified live.
- `wordwrap=False` is fixed inside `filedisplay`, so long quest paragraphs are not wrapped to the terminal width. The description markdown is written as one paragraph per line, so this shows as overlong lines.

## Open

- [ ] Verify paging on a live terminal: a quest success longer than 20 lines.
- [ ] Decide whether `filedisplay` should pass `wordwrap` through, and whether `width` should be removed or used.
- [ ] Decide whether `echo_file` should use the terminal's paging, not `input()`.
