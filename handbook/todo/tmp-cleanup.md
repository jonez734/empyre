# Clean run artifacts from /tmp

Status: done. /tmp is per-account in this sandbox; this account's test and install artifacts were removed.

- [x] Confirmed no opencode test or install process was running.
- [x] Removed `opencode`-owned entries from `/tmp`: `bed-*` test directories, `tmp*` directories, `pytest-of-opencode`,
      and `build-zoid6-wheels.log`.
- [x] Left `/tmp/.3cfcddfffffff6dd-00000000.so`. It is `libopentui.so` (the OpenTUI native rendering library, Zig 0.15.2),
      extracted to a hidden temp file by the opencode CLI when it starts. It is expected, regenerated on each opencode run,
      and should be ignored by cleanup. Do not delete it as a run artifact.
- [ ] If new artifacts appear from later test runs, remove them the same way (owned by `opencode`, with no process using them).
