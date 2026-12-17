# Barbarian market: the `market` shop, its stock, and its prices

Status: completed. The Market Shop now also stocks Realtor Advice offers; their menu remains separate from the commodity Market.

## Decisions (do not revisit)

- **Shop.** `market`, owner null (not an engine account), on the existing account `barbarians_bank`. The barbarians are not
  an engine member and must not be made one.
- **Commodity items.** grain, horses, timber, spices, and lumber (lumber is produced by the sawmill); these remain the Market
  menu's trades.
- **Realtor items.** foundries, mills, and markets are also Shop-stocked offers. They appear in Realtor Advice, not the Market
  commodity menu, and use their existing contextual prices: `base + holding // 2` (bases 2,000, 500, and 250).
- **Seed stock (configured in `market.seed`, restocked by a sysop only):** grain 20,000 (the `RESOURCES` default `GRAIN`),
  horses 100, timber 1,000, spices 0, lumber 0, foundries 400, mills 500, markets 500. Realtor defaults match the respective
  per-player maximum holdings; operators may change the shared starting supply in `empyre.json`.
- **Land is not stock.** It stays in `market.py` (`("land", 15, 100)`). Players keep buying and selling it there.
- **Prices (option C).** The shop has a fixed price and buy-back in `shop.__shop_item`. `market.py` keeps its scaling rule
  (`base + holding // divisor`) for player-to-market trade. The divisors stay in `market.py`.
- **Commodity buy-back is half the price.** Realtor offers use their own scaled quote resolver; the fixed row buy-back values
  below are catalog metadata and do not replace the live quote.

| Item | Shop price (sell) | Shop buy-back | `market.py` base, divisor |
|---|---|---|---|
| grain | 12 | 6 | 12, 50 |
| horses | 80 | 40 | 80, 20 |
| timber | 25 | 12 | 25, 50 |
| spices | 150 | 75 | 150, 10 |
| lumber | 60 | 30 | (none) |
| foundries | 7,000* | 1,000* | 2,000, 2 |
| mills | 2,000* | 250* | 500, 2 |
| markets | 1,000* | 125* | 250, 2 |

`*` Realtor item-row prices provide the required open Shop catalog and buy-back rows. The Realtor menu's resolver supplies the
contextual unit price above while the Shop API checks and moves the shared stock.

- **Where the prices live.** Commodity shop prices/buy-backs come from `RESOURCES` as `price`/`buyprice`; Realtor item rows
  use `RESOURCES.price` plus a buy-back placeholder, while the contextual base/divisor live in `market.seed.REALTOR_TRADES`.
- **Hotkeys.** Keys are menu UI, not shared item data. The commodity and Realtor menus choose their own keys.
- **Restock.** Sysop only, through `restock.add`. No refill process.

## Config (`empyre.json`)

| Key | Value | Code default |
|---|---|---|
| `market.seed.grain` | 20000 | `GRAIN` |
| `market.seed.horses` | 100 | 100 |
| `market.seed.timber` | 1000 | 1000 |
| `market.seed.spices` | 0 | 0 |
| `market.seed.lumber` | 0 | 0 |
| `market.seed.foundries` | 400 | `MAXFOUNDRIES` |
| `market.seed.mills` | 500 | `MAXMILLS` |
| `market.seed.markets` | 500 | `MAXMARKETS` |

The `zoid6.json` override for `empyre` keys is in `player-location.md`. It applies to these keys too.

## Steps

### 1. Prices in `RESOURCES`

- [x] `src/empyre/player.py` `RESOURCES`: add `price` and `buyprice` to `grain` (12, 6), `horses` (80, 40), `timber` (25, 12),
  `spices` (150, 75). Keep the existing `default`, `singular`, `plural`, `ship` fields unchanged.
- [x] Add `lumber` to `RESOURCES`: singular `board`, plural `boards`, default 0, `ship` `cargo`, `price` 60, `buyprice` 30.
- [x] Test each value by reading `RESOURCES` (eight checks: four prices, four buy-backs, plus lumber's two).
- [x] Test every existing `RESOURCES` entry still has `singular` and `plural` (the rule in the repo's README).

### 2. `market.py` reads the base price from `RESOURCES`

- [x] `src/empyre/market.py` `TRADES`: keep the tuples as `(name, base, divisor)`, but take `base` from `RESOURCES[name]["price"]`
  rather than a literal. Keep the divisor literal in `market.py`.
- [x] Test the scaling is unchanged: grain at holding 0 is 12; at holding 100 it is 14; horses at holding 0 is 80, at holding 20 is 81.
- [x] Test land is still `("land", 15, 100)`: land has no `RESOURCES` price, so it keeps its literal base. Record that exception in a test comment.
- [x] Test the Y ("your stats") and the trade menu still list all five player trades plus land.

### 3. Shop seed

- [x] `src/empyre/bank_install.py` (or a new `create_market(args, conn, config)` called from `install.py`): create the shop
  `market` on `barbarians_bank` with owner null, through `bbsengine6.shop` (the shop record insert, not a hand-written SQL).
- [x] Insert one `shop.__shop_item` row per item (commodities and Realtor offers): `price` and `buyprice` from
  `RESOURCES`, `status` `open`. (A hotkey was planned here; it was removed: a key is menu UI, not item data.) Use the seed's
  `on conflict do nothing` pattern.
- [x] Insert the `shop.__shop_storage` rows for commodities and Realtor offers, read from
  `market.seed` with the code defaults.
- [x] Test: the shop exists with a null owner, on `barbarians_bank`.
- [x] ~~Test: every item's hotkey is unique across all shops~~ superseded: items carry no hotkey (see bbsengine6 migrate_shop_item_drop_hotkey.sql).
- [x] Test: the stock quantities match the seed config.
- [x] Test: a rerun changes nothing (idempotent).

### 4. Restock and access

- [x] Test: `restock.add` on `market` succeeds for a sysop and is refused for anyone else.
- [x] Test: no code path refills the market on its own (no turn process writes `shop.__shop_storage` for `market`).

### 5. Land stays out of the shop

- [x] Test: `market.py` still lists land, and `shop.__shop_item` has no `land` row.

### 6. Config

- [x] Add `market.seed` to `empyre.json` with the values above, plus a code default for each. Test: a missing key uses the default.

### 7. zoid6.json override

- [x] Add the `empyre` override (shared with `player-location.md`). Test: an override in `zoid6.json` wins over `empyre.json`,
  and a missing override falls back.

### 8. Live

- [x] Rehearsal on `zoid6test` (done): backup `backups/zoid6test-market-pre-seed.sql`; the commodity and Realtor catalog rows
  are seeded on the `barbarians_bank` Shop (owner null), with seed-driven stock. A rerun is idempotent. `zoid6test` had
  `barbarians_bank` as `credits`; set it to `coins` to match live (a test-copy fix, not a seed change).
- [x] Live seed on `zoid6` (done): the market rows were already present and matched the commodity seed exactly. Realtor offers
  are added idempotently by the updated Market install step; no live install was run for this code change.

### 9. Checks

- [ ] Full empyre suite before each commit. The nine pty failures remain the only expected failures.
- [ ] Full bbsengine6 suite before each commit.
- [ ] Nothing pushed.
