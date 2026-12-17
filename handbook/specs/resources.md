# Empyre player resources

This reference lists the player counters in `empyre.player.RESOURCES`. The
`Price` and `Buy price` columns reproduce those fields; a dash means that field
is not defined there. They are not universal transaction prices: some game
menus supply context-specific prices, described below.

| Resource | Short description | Singular / plural | Price | Buy price |
| --- | --- | --- | ---: | ---: |
| `coins` | Currency. | coin / coins | 1 | — |
| `serfs` | Workers. | serf / serfs | — | — |
| `land` | Land holdings. | acre / acres | — | — |
| `grain` | Food, counted in bushels. | bushel / bushels | 12 | 6 |
| `soldiers` | Military personnel. | soldier / soldiers | 20 | — |
| `nobles` | Nobility. | noble / nobles | 25,000 | — |
| `palaces` | Palaces. | palace / palaces | 20 | — |
| `markets` | Markets. | market / markets | 1,000 | — |
| `mills` | Mills. | mill / mills | 2,000 | — |
| `foundries` | Foundries. | foundry / foundries | 7,000 | — |
| `shipyards` | Shipyards. | shipyard / shipyards | 8,000 | — |
| `diplomats` | Diplomatic personnel. | diplomat / diplomats | 50,000 | — |
| `navigators` | Navigation personnel. | navigator / navigators | 500 | — |
| `stables` | Stables. | stable / stables | 10,000 | — |
| `colonies` | Colonies. | colony / colonies | — | — |
| `spices` | Trade goods, counted in tons. | ton / tons | 150 | 75 |
| `cannons` | Cannons. | cannon / cannons | — | — |
| `cannonballs` | Ammunition for forts. | cannonball / cannonballs | — | — |
| `dragons` | Dragons. | dragon / dragons | — | — |
| `horses` | Horses. | horse / horses | 80 | 40 |
| `timber` | Timber, counted in logs. | log / logs | 25 | 12 |
| `lumber` | Boards made from logs. | board / boards | 60 | 30 |
| `rebels` | Rebels. | rebel / rebels | — | — |
| `exports` | Export goods, counted in tons. | ton / tons | — | — |
| `islands` | Islands. | island / islands | — | — |

## Context-specific prices

- **Market menu:** Its displayed unit price is `base + current holdings //
  divisor`. The resources are grain (base 12, divisor 50), land (15, 100),
  horses (80, 20), timber (25, 50), and spices (150, 10). Land's base price is
  defined in the market module because `land` has no `RESOURCES.price` field.
  This menu price is separate from the Market shop's fixed prices, which are
  seeded from `RESOURCES`. Source: `empyre/src/empyre/market/main.py`,
  `empyre/src/empyre/market/seed.py`.
- **Realtor's Advice:** Before calling the trade handler, the service overrides
  the `price` for foundries (`2000 + current foundries // 2`), mills (`500 +
  current mills // 2`), and markets (`250 + current markets // 2`). These are
  service-specific values, distinct from their `RESOURCES.price` fields.
  Source: `empyre/src/empyre/town/realtorsadvice.py`.

## Additional resource-like items

These names are used by buildings or combat, but are not entries in
`empyre.player.RESOURCES`:

| Item | Use | Price | Buy price | Stock / notes |
| --- | --- | ---: | ---: | --- |
| `gold` | Fort stock and island-combat loot. | — | — | No unit, price, buy price, or default amount is defined in the reviewed resource/building rules. |
| `ships` | Ships are separate records, not player counters. | 5,000 (display only) | — | `SHIP_DISPLAY.price` is used for messages; it is not a configured shop transaction price. |

Iron Works prices and stock are shop-item values in
`zoid6/src/zoid6/data/zoid6.json`. Cannonballs has a zero-default entry in
`RESOURCES`, but its price remains defined by the Iron Works shop item row.
Iron Works items are data-driven, so the shop's item list is not limited to
player-resource counters. Shop-only item keys persisted in a player's resource
JSON are hydrated on load and retained on save, with generic singular/plural
labels when no `RESOURCES` entry exists.

## Building and facility stocks

Empyre Shops use the Building/Shop split documented in
[`shops-and-buildings.md`](shops-and-buildings.md): every Empyre Shop is a
Building, while the Sawmill is Building-only. Building identity and bank-account
ownership are separate from Shop item/stock rows.

These are inventories or production flows, not new player-resource types unless
called out above:

- **Iron Works:** Its configured items are `cannons` (price 50, buy price 25,
  starting stock 3) and `cannonballs` (price 2, buy price 1, starting stock
  19). Both are player counters in `RESOURCES`; prices and finite Iron Works
  stock are stored separately as shop item/inventory data. Source:
  `zoid6/src/zoid6/data/zoid6.json`,
  `empyre/src/empyre/town/ironworks/seed.py`.
- **Market:** Shop stock consists of `grain`, `horses`, `timber`, `spices`, and
  `lumber`, all of which are in `RESOURCES`. Current configured starting stock
  is respectively 20,000; 100; 1,000; 0; and 0. The market seed takes item
  prices and buy prices from `RESOURCES`; these stock rows are not additional
  resource types. Source: `empyre/empyre.json`,
  `empyre/src/empyre/market/seed.py`.
- **Sawmill:** One batch consumes 2 `timber` (logs) and produces 1 `lumber`
  (board). It buys input from market stock and adds output to market stock;
  it does not keep a separate material inventory. The input price comes from
  `RESOURCES`. Source: `empyre/empyre.json`,
  `empyre/src/empyre/buildings.py`, `empyre/src/empyre/sawmill.py`.
- **Forts:** Each fort has its own `resources` JSON. A new fort starts with 3
  `cannons`; it starts with no `cannonballs` unless the configured
  `cannonballs_per_cannon` setting supplies them. A fort may hold `serfs`,
  `grain`, `cannons`, `gold`, `horses`, `spices`, `exports`, and
  `cannonballs`. Cannonballs are spent in combat; the configured capacity rule
  is 10 cannonballs per cannon. Building one fort consumes 5 tons of `timber`
  from the island. Source: `empyre/src/empyre/fort/lib.py`,
  `empyre/src/empyre/fort/cannonball.py`,
  `empyre/src/empyre/combat/island_attack.py`,
  `empyre/src/empyre/sql/__fort.sql`.
- **Islands:** Island `resources` JSON is documented for `serfs`, `soldiers`,
  `grain`, `horses`, `exports`, and `spices`. Fort construction also reads and
  spends island-held `timber`, though that key is not listed in the island
  schema comment. Source: `empyre/src/empyre/sql/__island.sql`,
  `empyre/src/empyre/fort/lib.py`.
- **Ships and colonies:** Ship `manifest` and colony `resources` are generic
  JSON fields; their schemas do not enumerate a resource-key registry or
  prices. Ships and colonies themselves are records, not resource counters.
  Source: `empyre/src/empyre/sql/__ship.sql`,
  `empyre/src/empyre/sql/__colony.sql`, and `SHIP_DISPLAY` in
  `empyre/src/empyre/player.py`.
- **Mercenary teams:** These are separate rows in `empyre.__mercs`, with
  `price`, `quantity`, and contract fields, not player counters. The Juice
  Bar checks for unclaimed teams, but its current hire action is a placeholder;
  the maintenance helper's generated costs are not a persisted or configured
  shop price list. Source: `empyre/src/empyre/sql/__mercs.sql`,
  `empyre/src/empyre/town/juicebar.py`,
  `empyre/src/empyre/maint/mercs.py`.

Other town actions transform existing counters rather than defining new
resources: Soldier Training trades one serf and one acre for one soldier, and
Soldier Promotion converts soldiers into nobles. Source:
`empyre/src/empyre/town/trainsoldiers.py`,
`empyre/src/empyre/town/soldierpromotion.py`.

The generic building row has no inventory/resources column, and the current
building recipe configuration defines the sawmill. Facility-held JSON and
shop rows are separate from the player-counter mapping; there is no single
broader registry for all such keys. Keep the player-counter table synchronized
with `RESOURCES` in `empyre/src/empyre/player.py`, and update the facility notes
when their configuration or storage rules change.
