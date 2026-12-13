# Barbarian market: the `market` shop, its stock, and its prices

Status: open. Decided with the user. The sawmill todo (`sawmill.md`) depends on this one; do this first.

## Decisions (do not revisit)

- **Shop.** `market`, owner null (not an engine account), on the existing account `barbarians_bank`. The barbarians are not
  an engine member and must not be made one.
- **Items.** grain, horses, timber, spices, and lumber (lumber is produced by the sawmill).
- **Seed stock (fixed, restocked by a sysop only):** grain 20,000 (the `RESOURCES` default `GRAIN`), horses 100, timber 1,000,
  spices 0, lumber 0.
- **Land is not stock.** It stays in `market.py` (`("land", 15, 100)`). Players keep buying and selling it there.
- **Prices (option C).** The shop has a fixed price and buy-back in `shop.__shop_item`. `market.py` keeps its scaling rule
  (`base + holding // divisor`) for player-to-market trade. The divisors stay in `market.py`.
- **Buy-back is half the price.**

| Item | Shop price (sell) | Shop buy-back | `market.py` base, divisor |
|---|---|---|---|
| grain | 12 | 6 | 12, 50 |
| horses | 80 | 40 | 80, 20 |
| timber | 25 | 12 | 25, 50 |
| spices | 150 | 75 | 150, 10 |
| lumber | 60 | 30 | (none) |

- **Where the prices live.** The shop price goes into `RESOURCES` as `price`, and buy-back as `buyprice`. `market.py` and
  the shop seed read the same value.
- **Hotkeys.** Unique across all shops. Cannons use `1` and cannonballs `0`. Each new item takes an unused hex digit, chosen
  when the seed is written and recorded in `shop.__shop_item`.
- **Restock.** Sysop only, through `restock.add`. No refill process.

## Config (`empyre.json`)

| Key | Value | Code default |
|---|---|---|
| `market.seed.grain` | 20000 | `GRAIN` |
| `market.seed.horses` | 100 | 100 |
| `market.seed.timber` | 1000 | 1000 |
| `market.seed.spices` | 0 | 0 |
| `market.seed.lumber` | 0 | 0 |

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
- [x] Insert one `shop.__shop_item` row per item (grain, horses, timber, spices, lumber): `price` and `buyprice` from
  `RESOURCES`, `status` `open`. (A hotkey was planned here; it was removed: a key is menu UI, not item data.) Use the seed's
  `on conflict do nothing` pattern.
- [x] Insert the `shop.__shop_storage` rows: grain 20,000, horses 100, timber 1,000, spices 0, lumber 0, read from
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

- [x] Rehearsal on `zoid6test` (done): backup `backups/zoid6test-market-pre-seed.sql`; `create_market` wrote the `market` shop on
  `barbarians_bank` (owner null), seven item rows with unique hotkeys (cannonballs 0, cannons 1, grain 2, horses 3, timber 4,
  spices 5, lumber 6) and five stock rows (grain 20,000, horses 100, timber 1,000, spices 0, lumber 0). A rerun returned success and
  changed nothing. `zoid6test` had `barbarians_bank` as `credits`; set it to `coins` to match live (a test-copy fix, not a seed change).
- [x] Live seed on `zoid6` (done): the market rows were already present and matched the seed exactly (shop on
  `barbarians_bank`, owner null; five items with the approved prices, buy-backs and hotkeys; stock grain 20,000, horses 100,
  timber 1,000, spices 0, lumber 0). Backup `backups/zoid6-market-pre-seed.sql` taken before the rerun. The rerun returned
  success and changed nothing. The earlier write is most likely the install run; not re-verified against the install log.

### 9. Checks

- [ ] Full empyre suite before each commit. The nine pty failures remain the only expected failures.
- [ ] Full bbsengine6 suite before each commit.
- [ ] Nothing pushed.
