# Player location, boarding, disembark, and the zoid6 override

Status: open. Decided with the user. Depends on `passenger-ship.md`.

Location model:
- `empyre.__player.location` (text, default `mainland`) is authoritative for where a player is.
- Forms: `mainland`, `island:<name>`, `ship:<ship-moniker>`, or a sea name.
- A player aboard a ship has the location `ship:<ship-moniker>`. The ship keeps its own location (`mainland`, `island:<name>`,
  or a sea name).
- Existing and new players start at `mainland`.

Place rule (who counts as being at the same place):
- A player's place is their location if it is `mainland` or `island:<name>`.
- A player whose location is `ship:<moniker>` is at the place of that ship's location, if the ship is at mainland or an island.
- A player at sea (their ship at a sea) shares a place only with players on the same ship.

Two players may transfer when they share a place, or are on the same ship. Mainland is a place only through the ship rule
above, until a real dock exists (`dock.py` is a menu, not a location; a real dock is a separate todo).

Board and disembark:
- Board: a player at `mainland` or `island:<name>` boards a ship at the same place. Location becomes `ship:<moniker>`. The
  ship's kind must carry the people they bring (tag rule, see `passenger-ship.md`).
- Disembark: a player on a ship docked at `mainland` becomes `mainland`; on a ship docked at `island:<name>` becomes
  `island:<name>`. A player on a ship at sea cannot disembark.
- Each board and disembark changes the player row and the ship row in one transaction.
- Menu keys to be set when the ship menu is extended: `B` board, `D` disembark. "Go ashore" (`I`) already opens the island
  menu and stays as it is.
- Who may board: any player at the same place. The ship's owner and crew rule is not decided; decide before the board step.

Todo:
- [ ] Add `location` to `empyre.__player` (`__player.sql`), default `mainland`. Migration for live `zoid6`, rehearsed on `zoid6test` first (backup, apply, second run a no-op).
- [ ] Set existing players to `mainland` in the migration.
- [ ] Add the place function: player's place from their location and their ship's location. Test each form, including a player at sea.
- [ ] Add board: refuse at sea, refuse when the ship's kind does not carry the player's people. Test both refusals with nothing changed.
- [ ] Add disembark: refuse at sea; move to the ship's dock or island. Test both moves.
- [ ] Two-player transfer: allowed on the same place or the same ship; refused otherwise. Test allowed and refused cases.
- [ ] Decide who may board (any player at the place, or the owner and crew). Record the decision here before the board step.
- [ ] Set the menu keys `B` and `D` on the ship menu. Test the menu lists them.
- [ ] Add the `zoid6.json` override for `empyre` keys: an `empyre` section in `zoid6.json` overrides `empyre.json` values, with a test that the override wins and a missing override falls back to `empyre.json`.
- [ ] Full empyre suite before each commit.
