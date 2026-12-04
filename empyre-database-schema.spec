# Empyre Database Schema

This file documents the database schema for the Empyre empire building game. Both tables and views are documented since views are critical for the application layer.

## Schema Overview

The `empyre` schema contains base tables (prefixed with `__`) and public views that provide timezone-adjusted data to clients.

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

Wraps `empyre.__newsentry` for news display.

### empyre.mercs

Wraps `empyre.__mercs` with timezone-adjusted timestamps and computed contract end.

| Column | Type | Description |
|--------|------|-------------|
| * | * | All columns from __mercs |
| contractstartlocal | timestamptz | User's local contract start |
| contractend | timestamptz | Computed contract end (absolute) |
| contractendlocal | timestamptz | User's local contract end |

## SQL Files

The schema is split across multiple SQL files:

| File | Contents |
|------|----------|
| schema.sql | Schema creation and grants |
| player.sql | Player table and view |
| ship.sql | Ship table |
| shipview.sql | Ship view |
| island.sql | Island table and view |
| fort.sql | Fort table and view |
| colony.sql | Colony table and view |
| newsentry.sql | News entry table and view |
| mercs.sql | Mercenaries table and view |
| empyre.sql | Master file that includes all above |

## Row Security

Views automatically filter data based on the current user via `CURRENT_USER` session variable, providing data isolation between players.
