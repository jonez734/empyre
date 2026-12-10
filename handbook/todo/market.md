# Barbarian market: the `market` shop, its stock, and its prices

Status: open. Decided with the user. Depends on nothing; the sawmill todo (`sawmill.md`) depends on this one.

## Decisions

- **Shop.** `market`, owner null (not an engine account), on the existing account `barbarians_bank`.
- **Items.** grain, horses, timber, spices, and lumber (lumber comes with the sawmill).
- **Seed stock (fixed quantities, restocked by a sysop only):**
  - grain: 20,000 bushels (the `RESOURCES` default, `GRAIN`);
  - horses: 100;
  - timber: 1,000 logs;
  - spices: 0;
  - lumber: 0 (the sawmill produces it).
- **Land is not stock.** It stays in `market.py` (`("land", 15, 100)`), so players keep buying and selling it there.
- **Prices (option C).** The shop has a fixed price and buy-back in `shop.__shop_item`. `market.py` keeps its scaling rule
  for player-to-market trade. The divisors stay in `market.py`.

  | Item | Shop price (sell) | Shop buy-back | `market.py` base, divisor |
  |---|---|---|---|
  | grain | 12 | 6 | 12, 50 |
  | horses | 80 | 40 | 80, 20 |
  | timber | 25 | 12 | 25, 50 |
  | spices | 150 | 75 | 150, 10 |
  | lumber | 60 | 30 | (none) |

- **Where the base prices live.** The base price moves into `RESOURCES` as `price` (and `buyprice` is half of it), so
  `market.py` and the shop seed read one source. The divisor is the scaling for `market.py` only.
- **Hotkeys.** Unique across all shops (cannons `1`, cannonballs `0`). Each new item takes an unused hex digit, chosen at the
  time of the seed. Lumber takes one too.
- **Restock.** Sysop only, through `restock.add`. No refill.

## Config (`empyre.json`)

- `market.seed`: `{grain: 20000, horses: 100, timber: 1000, spices: 0}`, with code defaults matching.
- The `zoid6.json` override for `empyre` keys is covered in `player-location.md` and applies here too.

## Todo

- [ ] Add `price` and `buyprice` (the shop values above) to the `RESOURCES` entries for grain, horses, timber and spices, and `price` 60 and `buyprice` 30 for lumber. Test each value.
- [ ] Make `market.py` read its base prices from `RESOURCES`, keeping the divisors in `market.py`. Test the scaling is unchanged: grain price at holding 0 is 12, at holding 100 is 14.
- [ ] Seed step: create the `market` shop on `barbarians_bank`, owner null. Test the shop exists with no owner.
- [ ] Seed step: add a `shop.__shop_item` row for each item with price and buyprice from `RESOURCES`, and a hotkey unused across all shops. Test each hotkey is unique.
- [ ] Seed step: write the seed stock rows in `shop.__shop_storage` (grain 20,000, horses 100, timber 1,000, spices 0, lumber 0). Test the quantities.
- [ ] Seed is idempotent: a rerun changes nothing. Test it.
- [ ] Restock is sysop-only through `restock.add`; a non-sysop is refused. Test it.
- [ ] Confirm land is not in the shop: `market.py` still lists land and the shop has no land row. Test both.
- [ ] Add `market.seed` to `empyre.json`, with a code default. Test a missing key uses the default.
- [ ] Add the `zoid6.json` override for `empyre` keys (shared with `player-location.md`).
- [ ] Full empyre suite and bbsengine6 suite before each commit. Nothing pushed.
