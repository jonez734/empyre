# Sail, sea grid, and island discovery

## Decisions

- **Sail moves the ship's `location`** between `mainland`, named seas (`sea:north`, `sea:south`, `sea:east`), and any island row in `empyre.__island`.
- **Navigator required.** A ship with no navigator cannot sail.
- **Status:** `sailing` while at sea, `docked` at a port (`mainland` or an island).
- **Discovery:** at sea, a 1-in-6 sighting roll (archive `mdl.emp.delx2.txt:50500-50502`, `usr(30)+1 > 5`). On a sighting, the player chooses explore (`E`) or continue (`C`). Explore rolls the archive's six outcomes (`usr(6)`, `mdl.emp.delx2.txt:50533-50600`). The 90,000-gold chest is outcome 1.
- **Claim cost:** coins = 1000 + `fraction(201)`, so 1000 to 1200. Paid through `bank.BankService.remove_funds`, like other coin spends.
- **Claiming** creates an `empyre.__island` row: `playermoniker`, `discoveredbymoniker`, `datediscovered`, `location` (the sea where it was found), and `resources = {"serfs": {"value": 10}}`.
- **Any island, regardless of ownership.** A ship can sail to any island row.
- **Island soldiers block a claim** until island combat exists. Island combat is not in this change.
- **Quest 6 (`islandofspice`) fires on arrival at a sea.** A mermaid quest is not built: it needs a story and reward first.

## Schema

- `empyre.__island`: `location text`, `acres bigint`, and the `moniker` key (renamed from `name`).
- `empyre.__fort`: new table (see `sql/fort.sql`).
- Existing databases: `ALTER TABLE empyre.__island ADD COLUMN location text;`, `ALTER TABLE empyre.__island ADD COLUMN acres bigint;`, `ALTER TABLE empyre.__island RENAME COLUMN name TO moniker;`, and create `empyre.__fort` from `sql/fort.sql`.

## Status

Built and verified against the test database:

- Sailing between mainland, seas, and islands (`ship/sail.py`), with a navigator required.
- Arriving at a sea runs the Island of Spice quest, then discovery (`on_sea_arrival`).
- Discovery (`island/discover.py`): the archive's 1-in-6 sighting (`mdl.emp.delx2.txt:50500-50502`), explore or continue, a claim that pays through the bank and creates or takes an island at the sea. Ships at sea come from `empyre.__ship`.
- A defended unowned island cannot be claimed (`claim_blocked`). Island combat, which clears soldiers, is in `handbook/todo/island-combat.md`.
- Island size in acres (`island.min_acres` and `island.max_acres` in `empyre.json`).

## Open

- **Mermaid quest:** story and reward needed before it can be built.
- **Island combat:** see `handbook/todo/island-combat.md`. The archive attack model is built (`combat/island.py`, `mdl.emp.delx2.txt:50304-50375`); the caller that applies outcomes is not.
