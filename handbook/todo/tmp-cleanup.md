# Clean run artifacts from /tmp

Status: done. /tmp is per-account in this sandbox; this account's test and install artifacts were removed.

- [x] Confirmed no opencode test or install process was running.
- [x] Removed `opencode`-owned entries from `/tmp`: `bed-*` test directories, `tmp*` directories, `pytest-of-opencode`,
      and `build-zoid6-wheels.log`.
- [x] Left `/tmp/.3cfcddfffffff6dd-00000000.so` (a hidden file dated Dec 10, not from this work, and not removed).
- [ ] If new artifacts appear from later test runs, remove them the same way (owned by `opencode`, with no process using them).
