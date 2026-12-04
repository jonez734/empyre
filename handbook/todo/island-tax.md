# Island tax and fort loss (not built)

Deferred from the island/fort work. The yearly report only does the census for now.

## Archive rule

From `archive/empire6/mdl.emp.delx1.txt:51180-51200`:

- The king taxes each island that has forts (`x(13)`).
- The tax is `int((rnd(1)*(island serfs + island soldiers)) * (ships + 1) / forts)`.
- The owner pays it from cash. If the cash is short, the island loses one fort.

## What it needs

- Forts are rows in `empyre.__fort`, one per fort, so a lost fort is a deleted row for that island.
- The tax is per island, so it needs each island's serfs and soldiers (`resources`), and the island's fort count.
- Ships: the archive uses the player's ship count. Ships are rows in `empyre.__ship`, so use `ship.lib.count`.
- Cash: the bank (`bank_service.remove_funds`), as other coin spends do.

## Open

- Whether a lost fort's cannons are lost with it.
- Whether the tax is charged in the yearly report (archive) or on the island visit.
