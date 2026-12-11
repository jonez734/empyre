# Per-island building cap for bigger islands (deferred)

Status: deferred. The sawmill cap is one per owner per island, and the todo says bigger islands may hold more buildings.

- [ ] Decide how island size is recorded (a column on `empyre.island`, or a size band from the island's land).
- [ ] Decide the cap per size band, and where it lives (`empyre.json` under `buildings`).
- [ ] Change `buildings.can_build` to read the cap from the island's size, with the current value as the default.
- [ ] Test: a larger island allows more than one sawmill per owner; a smaller island still allows one.
