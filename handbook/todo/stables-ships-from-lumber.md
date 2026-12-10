# Build stables and ships from lumber (deferred)

Status: deferred, from `sawmill.md`. Lumber is produced by the sawmill and sold by the market; nothing consumes it yet.

Facts:
- `www/handbook/README.md`: "need sawmill to use lumber to build stables, ships, etc".
- Stables and ships are bought today (`player.py` attribute prices, stables 10000, shipyards 8000), not built from a material.
- `lumber` is in `RESOURCES` (board/boards, cargo, default 0, price 60, buy-back 30).

- [ ] Decide the cost of one stable and one ship in lumber (boards), and whether coins are still charged on top.
- [ ] Decide whether a build consumes lumber from the owner's resources or from the market.
- [ ] Add the cost rule to `empyre.json` under `buildings`, with code defaults.
- [ ] Refuse a build with nothing changed when the owner holds too few boards. Test it.
- [ ] Decide whether a stable or ship built this way counts against the existing caps (`HORSESPERSTABLE`, shipyards).
- [ ] Full empyre suite before the commit.
