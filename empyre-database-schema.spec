# Empyre Database Schema

This file documents the database schema for the Empyre empire building game. Both tables and views are documented since views are critical for the application layer.

## Schema Overview

The `empyre` schema contains base tables (prefixed with `__`) and public views that provide timezone-adjusted data to clients.

Each table lives in its own file, `__<name>.sql`, with its table grants. Each view lives in `<name>.sql`, with its view grants
(`handbook/todo/sql-table-view-split.md`). Every view carries the player's timezone (`engine.__member.tz`) as `<column>local`.
`empyre --install` loads the table files first, then the views, and `empyre --startup` verifies them.

## Tables

### empyre.__player

Player accounts and game state.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| membermoniker | citext | FK → engine.__member(moniker) | BBS member reference |
| moniker | citext | UNIQUE | Player name |
| datelastplayed | timestamptz | | Last play timestamp |
| datecreated | timestamptz | | Account creation timestamp |
| rank | bigint | | Player rank (0=Lord, 1=Prince, 2=King, 3=Emperor) |
| previousrank | bigint | | Previous rank before promotion |
| daterankchanged | timestamptz | | Last rank change timestamp (promotion or demotion) |
| points | bigint | | Empire rating from the archive's formula (mdl.emp.delx3.txt:50317-50319); recomputed by adjust() |
| datewon | timestamptz | | Set once, when the player first meets the win test; the game does not end |
| turncount | bigint | | Turns played today |
| weatherconditions | bigint | | Current weather condition |
| soldierpromotioncount | bigint | | Number of soldier promotions |
| combatvictorycount | bigint | | Number of combat victories |
| beheaded | boolean | | Execution status |
| training | bigint | | Training level |
| taxrate | bigint | | Tax rate percentage (0-100) |
| resources | jsonb | | Game resources (coins, serfs, land, grain, soldiers, etc.) |

### empyre.__ship

Player-owned vessels.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| moniker | citext | PK, UNIQUE | Ship name |
| playermoniker | citext | FK → empyre.__player(moniker) | Owner |
| location | text | | Current location |
| status | text | | Ship status |
| manifest | jsonb | | Cargo and passenger manifest |
| navigator | boolean | | Has navigator |
| kind | text | | Ship type (cargo, passenger, military) |
| datedocked | timestamptz | | When ship docked |
| datecreated | timestamptz | | Creation timestamp |
| createdbymoniker | citext | FK → engine.__member(moniker) | Creator |
| dateupdated | timestamptz | | Last update timestamp |
| updatedbymoniker | citext | FK → engine.__member(moniker) | Last updater |

### empyre.__island

Islands discovered on a voyage and claimed by a player. Monikers are `island-<n>` for new islands.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| moniker | citext | PK, UNIQUE | Island moniker (renamed from `name`) |
| playermoniker | citext | FK → empyre.__player(moniker) | Owner (the island's forts belong to this player) |
| resources | jsonb | | Island stock (see keys below) |
| status | text | | `claimed` or unclaimed |
| datediscovered | timestamptz | | Discovery timestamp |
| discoveredbymoniker | citext | FK → empyre.__player(moniker) | Discoverer |
| location | text | | Sea the island was sighted from (`sea:north`, `sea:south`, `sea:east`) |
| acres | bigint | | Size in acres, drawn at claim between `island.min_acres` and `island.max_acres` (empyre.json) |

`resources` keys, from the archive's stats screen (`mdl.emp.delx3.txt:50029-50037`, island column): `serfs` (x(20)),
`soldiers` (x(22)), `grain` (x(18)), `horses` (x(24)), `exports` (x(26)), `spices` (x(25)), and `timber` (island stock,
spent on assembling forts). Keys are not enforced by the database.

### empyre.__fort

Forts built on an island from timber. A fort is never carried on a ship.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| moniker | citext | PK, UNIQUE | `<island moniker> #<n>` (see below) |
| islandmoniker | citext | FK → empyre.__island(moniker), cascade | Island the fort stands on |
| resources | jsonb | | `{"cannons": {"value": n}}`; 3 when built, capped by `fort.cannon_cap` |
| datebuilt | timestamptz | | Build timestamp |
| builtbymoniker | citext | FK → empyre.__player(moniker) | Builder |

A fort's owner is the owner of its island (`__island.playermoniker`). Monikers are numbered per island, and a gap left by
a removed fort is not reused. Building costs 5 tons of island `timber` per fort (`mdl.emp.delx2.txt:50215-50219`).

### empyre.__colony

Player-established colonies on islands.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| name | text | PK, UNIQUE | Colony name |
| foundermoniker | citext | FK → empyre.__player(moniker) | Colony founder |
| islandname | citext | FK → empyre.__island(moniker) | Location island |
| resources | jsonb | | Colony resources |
| datefounded | timestamptz | | Founding timestamp |
| status | text | | Colony status |

### empyre.__newsentry

Game news and event log.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| id | bigserial | PK | Unique identifier |
| message | text | | News message |
| status | text | | Publication status |
| datecreated | timestamptz | | Creation timestamp |
| playermoniker | citext | FK → empyre.__player(moniker) | Related player |
| membermoniker | citext | FK → engine.__member(moniker) | BBS member |

### empyre.__mercs

Hired mercenary teams.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| teammoniker | text | PK, UNIQUE | Team name |
| hiredbymoniker | citext | FK → empyre.__player(moniker) | Hiring player |
| price | bigint | | Hire price |
| quantity | bigint | | Number of mercenaries |
| contractstart | timestamptz | | Contract start |
| contractduration | interval | | Contract duration |

### empyre.__history

Per-turn history for any subject (islands now; players and empire summaries later). Long format: one row per
(subject, turn, metric), so a new metric is a new row, not a column.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| id | bigserial | PK | Row identifier |
| subjecttype | text | UNIQUE with the rest | `island` (others later) |
| subjectkey | citext | UNIQUE with the rest | The island or player moniker |
| turnts | timestamptz | UNIQUE with the rest | The play's `datelastplayed`; the turn key (not `turncount`, which can move backward) |
| metric | text | UNIQUE with the rest | `births`, `natural_deaths`, `captured`, `colony` |
| value | bigint | not null | The metric's value for that turn |
| datecreated | timestamptz | default now() | Write time |

Unique on `(subjecttype, subjectkey, turnts, metric)`. Writes upsert, so re-running a play replaces its values.

### empyre.__shop

The shop record: one row per shop. The Iron Works is `ironworks`, created by `empyre --install` (open, no owner).

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| moniker | citext | PK | Shop moniker (`ironworks`) |
| location | text | | Where the shop is (`town`) |
| status | text | | `open` or closed |
| ownermoniker | citext | FK → empyre.__player(moniker), set null | Owner; null until a sysop sets one |
| dateupdated | timestamptz | | Last update |
| modulepath | text | | The screen that runs the shop (`ironworks_screen`) |

### empyre.__shop_item

An item a shop can sell. The Iron Works sells `cannons` and `cannonballs`, seeded by the install.

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| moniker | citext | PK | Item name |
| location | text | | Where it is sold |
| status | text | | `open` or closed |
| ownermoniker | citext | FK → empyre.__player(moniker), set null | Owner |
| dateupdated | timestamptz | | Last update |
| modulepath | text | | The screen that sells it |

### empyre.__shop_storage

Stock: how many of an item a shop holds. One row per (shop, item).

| Column | Type | Constraints | Description |
|--------|------|-------------|--------------|
| shopmoniker | citext | PK (with itemmoniker), FK → empyre.__shop, cascade | The shop |
| itemmoniker | citext | PK (with shopmoniker), FK → empyre.__shop_item, cascade | The item |
| count | bigint | not null, default 0, >= 0 | Units in stock |
| dateupdated | timestamptz | | Last change |
| price | bigint | | Price, if set per shop |
| modulepath | text | | The screen that handles the item |

A sale takes its count from stock first; a sale larger than the stock is refused. A sysop restocks with no coins. The
primary key on `(shopmoniker, itemmoniker)` makes the install's insert-if-missing real.

## Views

Views wrap base tables and provide timezone-adjusted timestamps based on the current user's preferences. All views join with `engine.__member` to obtain the user's timezone (`tz`).

### empyre.player

Wraps `empyre.__player` with timezone-adjusted timestamps.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __player |
| datelastplayedlocal | timestamptz | User's local last played time |
| daterankchangedlocal | timestamptz | User's local rank change time |

### empyre.ship

Wraps `empyre.__ship` with timezone-adjusted timestamps.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __ship |
| datedockedlocal | timestamptz | User's local dock time |
| datecreatedlocal | timestamptz | User's local creation time |
| dateupdatedlocal | timestamptz | User's local update time |

### empyre.island

Wraps `empyre.__island` with timezone-adjusted timestamps.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __island |
| datediscoveredlocal | timestamptz | User's local discovery time |

### empyre.fort

Wraps `empyre.__fort` with timezone-adjusted timestamps.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __fort |
| datebuiltlocal | timestamptz | User's local build time |

### empyre.colony

Wraps `empyre.__colony` with timezone-adjusted timestamps.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __colony |
| datefoundedlocal | timestamptz | User's local founding time |

### empyre.newsentry

Wraps `empyre.__newsentry` for news display, with the send time in the player's timezone.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __newsentry |
| datecreatedlocal | timestamptz | User's local creation time |

### empyre.mercs

Wraps `empyre.__mercs` with timezone-adjusted timestamps and computed contract end.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __mercs |
| contractstartlocal | timestamptz | User's local contract start |
| contractend | timestamptz | Computed contract end (absolute) |
| contractendlocal | timestamptz | User's local contract end |

### empyre.history

Wraps `empyre.__history` with the write time in the player's timezone.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __history |
| datecreatedlocal | timestamptz | User's local write time |

### empyre.history_turn

Pivot of `empyre.__history`: one row per subject and turn, each metric in its own column (a missing metric reads as 0).

| Column | Type | Description |
|--------|------|-------------|
| subjecttype | text | Subject type |
| subjectkey | citext | Subject moniker |
| turnts | timestamptz | The turn (the play's `datelastplayed`) |
| turntslocal | timestamp | The turn in the user's timezone (a local time, no zone) |
| births | numeric | Newborns that turn |
| natural_deaths | numeric | Natural deaths that turn |
| captured | numeric | Serfs captured that turn |
| colony | numeric | Colony serfs that turn |

### empyre.shop

Wraps `empyre.__shop` with the update time in the player's timezone.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __shop |
| dateupdatedlocal | timestamptz | User's local update time |

### empyre.shop_item

Wraps `empyre.__shop_item` with the update time in the player's timezone.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __shop_item |
| dateupdatedlocal | timestamptz | User's local update time |

### empyre.shop_storage

Wraps `empyre.__shop_storage` with the update time in the player's timezone.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __shop_storage |
| dateupdatedlocal | timestamptz | User's local update time |

## SQL Files

Each table and view has its own file. The install loads the table files first (`__<name>.sql`), then the views (`<name>.sql`).

| File | Contents |
|------|----------|
| `__player.sql`, `player.sql` | Player table; player view |
| `__ship.sql`, `ship.sql` | Ship table; ship view |
| `__island.sql`, `island.sql` | Island table; island view |
| `__fort.sql`, `fort.sql` | Fort table; fort view |
| `__colony.sql`, `colony.sql` | Colony table; colony view |
| `__newsentry.sql`, `newsentry.sql` | News table; news view |
| `__mercs.sql`, `mercs.sql` | Mercenaries table; mercs view |
| `__history.sql`, `history.sql` | History table; history and history_turn views |
| `__shop.sql`, `shop.sql` | Shop table; shop view |
| `__shop_item.sql`, `shop_item.sql` | Shop item table; shop item view |
| `__shop_storage.sql`, `shop_storage.sql` | Shop stock table; shop storage view |
| `migrate_shop_storage.sql` | One-off: brings an existing `__shop_storage` to its current shape (runs before the classes) |

The class list is `CLASSES` in `src/empyre/startup/main.py`. `empyre --install` creates each missing class from its file, then
the owner pass moves every empyre object to `zoid6`, then it ensures the Iron Works shop record exists.

## Row Security

Views automatically filter data based on the current user via `CURRENT_USER` session variable, providing data isolation between players.
