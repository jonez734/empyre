# Fort install of cannonballs from the island menu

Status: open, low priority. The install rules and database function exist
(`install_balls` in `empyre/fort/lib.py`, tested). The island menu does not yet
offer the install.

Facts:
- `install_balls` moves balls from the player into a fort on the same island, up to the fort's cap.
- It refuses when the fort is not on the island or the player does not hold enough balls.
- The fort row is `empyre.__fort`, and the install locks both the player and the fort.

- [ ] Add an island menu option for installing cannonballs into a fort the player can reach.
- [ ] Prompt for the amount, with the player's balls and the fort's remaining cap shown.
- [ ] Call `empyre.fort.lib.install_balls` and show its message.
- [ ] Tests: the menu offers the option only when the player has balls and a fort on the island.
- [ ] Verify on `zoid6test` with a player who has balls.
