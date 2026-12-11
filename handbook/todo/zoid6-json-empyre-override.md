# zoid6.json: an empyre section for overrides

Status: open, low priority. The override reader is in place in `empyre/buildings.py` and falls back to `empyre.json`, but
`zoid6.json` (zoid6 repo) has no `empyre` section yet.

- [ ] Decide which empyre keys an operator may override from `zoid6.json` (for example the credit rate and the seed float).
- [ ] Add an `empyre` section to `zoid6/src/zoid6/data/zoid6.json` with those keys, using the current values.
- [ ] Test (empyre): a value in `zoid6.json`'s `empyre` section wins over `empyre.json`; a missing key falls back.
- [ ] Commit in the zoid6 repo, separately from any code change.
