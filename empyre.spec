# Empyre - Text-Based Empire Building Game Specification

## Project Overview

**Empyre** is a text-based empire building game designed to run on a Bulletin Board System (BBS). It is written in Python and uses the `bbsengine6` framework for terminal-based user interaction. Players build and manage their own empire by managing resources, expanding their territory, engaging in combat, and completing quests.

## Project Structure

```
empyre/src/empyre/
├── __init__.py              # Package initialization - runs main module
├── __main__.py             # CLI entry point
├── _version.py             # Version information (githash, datestamp)
├── main.py                 # Main game menu and player management
├── lib.py                  # Core game utilities and shared functions
├── market.py               # Market/commodity trading module
├── player.py               # Player class and player management functions
├── play.py                 # Main game loop - turn processing
├── startup/               # Install and startup verification (main.py: CLASSES, install_objects, verify)
├── instructions.py         # Display game instructions
├── NEW_PLAYER_QUICKSTART.md # New player quickstart guide
├── playerstatus.py         # Display player status
├── shownews.py             # Display game news
├── weather.py              # Weather system module
├── disaster.py             # Natural disaster system module
├── harvest.py              # Harvest/grain management module
├── endofturnreport.py      # End of turn report (census, income, expenses)
├── investments.py          # Investment/trading module
├── dock.py                 # Dock/port management module
├── shipyard.py             # Shipyard module
├── sail.py                 # Sailing module (see ship/sail.py)
├── sysopoptions.py        # Sysop/admin options module
├── generatenpc.py          # NPC generation utility
├── loadship.py            # Load ship with cargo
├── unloadship.py          # Unload ship cargo
├── install.py             # Installation module
├── quests.py-original     # Original quests module (backup)
├── sql/                   # SQL schema files (table in __<name>.sql, view in <name>.sql)
│   ├── __init__.py
│   ├── schema.sql         # Schema creation and grants
│   ├── __player.sql / player.sql      # Player table; player view
│   ├── __ship.sql / ship.sql          # Ship table; ship view
│   ├── __island.sql / island.sql      # Island table; island view
│   ├── __fort.sql / fort.sql          # Fort table; fort view
│   ├── __colony.sql / colony.sql      # Colony table; colony view
│   ├── __newsentry.sql / newsentry.sql # News table; news view
│   ├── __mercs.sql / mercs.sql        # Mercenaries table; mercs view
│   ├── __history.sql / history.sql    # History table; history and history_turn views
│   ├── __shop.sql / shop.sql          # Shop table; shop view
│   ├── __shop_item.sql / shop_item.sql         # Shop item table; view
│   ├── __shop_storage.sql / shop_storage.sql   # Shop stock table; view
│   ├── migrate_*.sql      # One-off migrations (shop_storage runs before the classes)
│   └── empyre_member_role.sql, empyre.sql      # Role setup and the legacy master include
├── town/                  # Town activities submodule
│   ├── __init__.py
│   ├── lib.py            # Town module utilities
│   ├── main.py           # Town menu
│   ├── naturaldisasterbank.py  # Disaster bank
│   ├── lucifersden.py   # Lucifer's Den ( tavern)
│   ├── trainsoldiers.py # Train serfs to soldiers
│   ├── realtorsadvice.py # Land purchase advice
│   ├── juicebar.py      # Juice bar (stub)
│   ├── soldierpromotion.py # Promote soldiers to nobles
│   ├── changetaxrate.py # Change tax rate
│   ├── ironworks.py     # Iron Works rules: prices, stock, buy-back, starting stock (zoid6.json)
│   ├── ironworks_menu.py # Iron Works menu (menu_next): buy, sell, sysop restock
│   ├── ironworks_screen.py # Iron Works town screen (key I)
│   └── cannonball_db.py # Iron Works purchases, sales, restock, install, and owner (database)
├── ship/                  # Ship management submodule
│   ├── __init__.py
│   ├── lib.py            # Ship utilities and Ship class
│   ├── main.py           # Ship management menu
│   ├── load.py           # Load cargo/passengers
│   ├── unload.py         # Unload cargo/passengers
│   ├── sail.py           # Sail between ports and seas (mainland, sea:north/south/east, islands)
│   └── manifest.py      # Ship manifest (stub)
├── combat/                # Combat submodule
│   ├── __init__.py
│   ├── lib.py            # Combat dispatcher (runmodule) and the location-neutral round rule
│   ├── island.py         # Attacking an island (archive mdl.emp.delx2.txt:50304-50375)
│   ├── lib.py            # Combat utilities
│   ├── main.py           # Combat menu
│   ├── attackarmy.py     # Attack enemy army
│   ├── attackpalace.py   # Attack enemy palace
│   ├── attacknobles.py   # Attack nobles
│   ├── senddiplomat.py   # Send diplomat/spy
│   ├── joust.py          # Jousting
│   └── dragon.py         # Dragon combat
├── colony/                # Colony management submodule
│   ├── __init__.py
│   ├── lib.py            # Colony utilities
│   └── main.py           # Colony management
├── island/                # Island submodule
│   ├── __init__.py
│   ├── lib.py            # Island lookups: resources, sizes, claims, stock
│   ├── discover.py       # Sighting, explore, and claim (archive mdl.emp.delx2.txt:50500)
│   └── main.py           # Island menu: assemble, install/remove cannons, sail
├── maint/                 # Maintenance/admin submodule
│   ├── __init__.py
│   ├── lib.py            # Maintenance utilities
│   ├── main.py           # Maintenance menu
│   ├── listplayers.py    # List all players
│   ├── resetempyre.py    # Reset empire
│   ├── scratchnews.py   # Manage news
│   └── mercs.py         # Manage mercenaries
├── quests/                # Quests submodule
│   ├── __init__.py
│   ├── lib.py            # Quest utilities
│   ├── main.py           # Quests menu
│   ├── module.py         # Quest module utilities
│   ├── raidpiratecamp.py # Raid pirate camp quest
│   ├── hauntedcave.py    # Haunted cave quest
│   └── zircon.py         # Zircon mage quest
└── data/                  # Game data files
    └── __init__.py
```

## Core Game Systems

### 1. Player Resources

Players manage the following resources:

| Resource | Default | Description |
|----------|---------|-------------|
| coins | 250,000 | Currency |
| serfs | 2,000 | Population/workers |
| land | 5,000 | Territory (acres) |
| grain | 20,000 | Food supply |
| soldiers | 40 | Military units |
| nobles | 3 | Nobility |
| palaces | 1 | residences |
| markets | 1 | Trade facilities |
| mills | 1 | Food processing |
| foundries | 2 | Manufacturing |
| shipyards | 0 | Ship construction |
| diplomats | 0 | Diplomatic agents |
| navigators | 0 | Ship crew |
| stables | 1 | Horse facilities |
| colonies | 0 | Overseas colonies |
| spices | 0 | Trade goods |
| cannons | 0 | Artillery |
| dragons | 0 | Mythical units |
| horses | 0 | Mounts |
| timber | 0 | Building materials |
| rebels | 0 | Rebel units |
| exports | 0 | Trade exports |

Not counters on the player (rows in their own tables): ships (`empyre.__ship`), forts (`empyre.__fort`), islands
(`empyre.__island`), and the Iron Works stock (`empyre.__shop_storage`, the shop's cannons and cannonballs, not the player's). Island stock (serfs, soldiers, timber and so on) lives in `empyre.__island.resources`. Island serfs
are summed over every island a player owns (`islandlib.getresource(args, moniker, "serfs")`) and count toward points and
the win test.

### 2. Player Attributes

| Attribute | Default | Description |
|-----------|---------|-------------|
| moniker | None | Player name |
| membermoniker | None | BBS member name |
| rank | 0 | Player rank (0=Lord, 1=Prince, 2=King, 3=Emperor) |
| previousrank | 0 | Previous rank |
| turncount | 0 | Turns played today |
| soldierpromotioncount | 0 | Soldier promotions |
| daterankchanged | None | Last rank change date (promotion or demotion) |
| points | 0 | Empire rating from the archive's formula (mdl.emp.delx3.txt:50317-50319); forts and cannons count here |
| datewon | None | Set once, when the player first meets the win test; the game does not end |
| combatvictorycount | 0 | Combat victories |
| weatherconditions | 0 | Current weather |
| beheaded | False | Execution status |
| datelastplayed | None | Last play timestamp |
| taxrate | 15 | Tax rate percentage |
| training | 1 | Training level |

### 3. Turn Processing Flow

Each game turn executes the following modules in order:
1. **market** - Trade commodities (grain, land, horses, timber, spices)
2. **weather** - Determines weather conditions
2. **disaster** - Random disasters (plague, rats, earthquake, volcano, tidal wave)
3. **harvest** - Grain harvesting and distribution
4. **town** - Town activities (optional)
5. **combat** - Combat actions (optional)
6. **shipyard** - Ship building (optional)
7. **dock** - Ship management (optional)
8. **investments** - Buy/sell resources
9. **endofturnreport** - End of turn report: census and financial summary

### 4. Rank System

Players advance through ranks based on their empire:
- **Lord** (rank 0): Starting rank
- **Prince** (rank 1): Requires markets≥10, diplomats>0, mills>5, foundries>1, shipyards>1, palaces>2, land/serfs>5.1, nobles>15, serfs>3000
- **King** (rank 2): Requires markets>15, mills≥10, diplomats>2, foundries>6, shipyards>4, palaces>6, land/serfs>10.5, serfs>3500, nobles>30
- **Emperor** (rank 3): Requires markets>23, mills≥10, foundries>13, shipyards>11, palaces>9, land/serfs>23.4, serfs≥2500

### 5. Weather System

Weather conditions affect gameplay:
| Value | Name | Effect |
|-------|------|--------|
| 1 | Poor | No rain, locusts migrate |
| 2 | Arid | Early frosts |
| 3 | Rain | Flash floods |
| 4 | Average | Good year |
| 5 | Long Summer | Fine weather |
| 6 | Fantastic | Great year! |

### 6. Disaster System

Random disasters (roll 1-12):
- **2**: Plague - kills serfs, soldiers, nobles
- **3**: Rats - consume grain
- **4**: Earthquake - destroy palaces, kill nobles
- **5**: Volcano - destroy markets, mills, foundries
- **6**: Tidal Wave - damage shipyards

### 7. Town Activities

Available town options:
- **Natural Disaster Bank**: Insurance against disasters
- **Lucifer's Den**: Tavern (stub)
- **Soldier Promotion**: Promote soldiers to nobles
- **Realtor's Advice**: Land purchase guidance
- **Change Tax Rate**: Adjust taxation (0-100%)
- **Train Serfs**: Convert serfs to soldiers
- **Player Status**: View current status

### 8. Combat System

Combat options:
- Attack Army
- Attack Palace
- Attack Nobles
- Send Diplomat (espionage)
- Joust (tournament)

### 9. Ship System

Ship management:
- Build ships (requires shipyards)
- Load cargo/passengers
- Unload cargo/passengers
- Sail to locations (mainland, islands)
- Ship types: Cargo, Passenger, Military

### 10. Quests System

Available quests:
- Raid the Pirate's Camp
- Mystery of the Haunted Cave
- Rescue the Maiden's Sister
- The Quest of the Gods
- Eradicate the Evil Cult
- Search for the Island of Spice
- Quest for the Legendary Bird City
- Look for the Mountain-Side Ship
- Seek Arch-Mage Zircon's Help

### 11. Bottombar Fragments

The bottombar's right side is rendered from three fragments registered with
`bbsengine6.io.screen` at module init time (`empyre.lib.init()`). Each fragment
is a callable that takes `**kwargs` and returns a string. On every call to
`screen.setbottombar(left)` the registered fragments are invoked and joined
with `" | "`. The notification status (e.g. `F2: notify (N)`) is
auto-prepended by `bbsengine6.io.screen._render_bottombar_fragments()`.

| Fragment | Renders |
|----------|---------|
| `_empyre_turns_fragment`  | `N turns remain` (uses `TURNSPERDAY - player.turncount`) |
| `_empyre_player_fragment` | `*player_moniker` (asterisk when `player.isdirty()`) |
| `_empyre_coins_fragment`  | `X coins` (with ` \| debug` suffix when `args.debug`) |

Fragments read from module-level state (`empyre.lib._current_player`,
`empyre.lib._current_args`) that the `lib.setbottombar()` wrapper updates on
each invocation. Returning `""` from a fragment causes it to be omitted from
the joined output, so the no-player path renders no right-side content.

**Caller pattern:** every module calls `libempyre.setbottombar(args, "label",
player=player)`. The wrapper updates state and invokes
`screen.setbottombar("label")`; the right side renders automatically from the
fragments.

**Lifecycle:** fragments are registered in `empyre.lib.init()` (called when
the empyre module is loaded by `bbsengine6`) and unregistered in a
`try/finally` block in `empyre.main.main()`. The unregister step only
removes empyre's own items from `bbsengine6.io.screen._bottombar_fragments`,
so fragments registered by other modules (e.g. console) are preserved when
the player quits empyre.

## Database Schema

See [empyre-database-schema.spec](empyre-database-schema.spec) for complete schema documentation including tables and views.

## Dependencies

- **bbsengine6**: BBS engine framework for terminal UI
- **psycopg2-binary**: PostgreSQL database driver
- **python-dateutil**: Date/time utilities

## Configuration

- Database: PostgreSQL (default: zoid6)
- Database host: localhost
- Database port: 5432
- Turns per day: 99
- Default tax rate: 15%

## Entry Points

- CLI: `python -m empyre`
- BBS Module: Integrated via bbsengine6
