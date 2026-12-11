# Clean run artifacts from /tmp

Status: open, low priority. /tmp is not shared between accounts, so run artifacts there are lost and must not be relied on.

- [ ] Remove `/tmp/bed-967` and `/tmp/bed-opencode-bank-test-*` after checking no process is using them.
- [ ] Remove `/tmp/build-zoid6-wheels.log` and any `/tmp/*.log` from the zoid6 and bed runs.
- [ ] Confirm `ls /tmp` shows nothing from this work.
