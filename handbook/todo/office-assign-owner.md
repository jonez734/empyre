# Office: O assigns the shop owner

Status: building.

## Decisions (from the user)

- A sysop can set the Iron Works owner to any player. Assigning is sysop only.
- The owner must be an existing player (the foreign key and the existence check stay). No schema change.
- A blank entry clears the owner to none.
- The prompt tab-completes over the player records (`empyre.__player`).
- `O` inside the office means assign owner. The office help lists `O owner` so the overlap with the shop's `O` (office) is explained.

## Steps (tests first, one commit per step)

- [ ] 1 `O` is in the office letters for a sysop only (`RLIOX`); the owner's letters stay `LIX`.
- [ ] 2 `O` prompts for a moniker with tab completion over `empyre.__player`; a blank clears the owner.
- [ ] 3 A name calls `set_owner(sysop=True)`; a blank calls `clear_owner` (ownermoniker to null). Both show the message.
- [ ] 4 The office help text lists `O owner`.
- [ ] 5 Tests: non-sysop never reaches the assign path and nothing is written; an unknown name is refused and the owner is
      unchanged; a valid name sets the owner and the next `L` or `O` view shows it; a blank clears it to none.
