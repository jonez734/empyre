# Sawmill: building, seed, cap, and production

Status: open. Decided with the user. Depends on `market.md` (the `market` shop and its lumber item). Code changes come after this
todo is committed.

## Decisions

- **Building model.** A building has a moniker, a kind (`sawmill`), a location (`mainland` or `island:<name>`), a
  `bankaccount` (references `bank.__account`), and an `ownermoniker` that is null by default. A building does not need an owner.
  Table: `empyre.__building`.
- **Account.** Every building has its own bank account, created with the building, currency `coins`, unowned. Moniker follows
  the bank rule (`name` or `name:suffix`), for example `sawmill:<island>:<n>` or `sawmill:mainland:<n>`.
- **Seed.** One sawmill at install, unowned, at `mainland`. Funded in one transaction: debit `bank.building_seed_credits`
  (3,333) credits from `zoid6_bank`, credit `credits x bank.credit_to_coin_rate` (3) = 9,999 coins to the building account.
  This is the same remove-then-add pattern as `town/naturaldisasterbank.py`.
- **Cap.** One sawmill per owner per island. Enforced by refusing the build, not by destroying buildings. Note: bigger islands
  can hold more buildings, so the per-island value is to be revisited with island size.
- **Mainland.** Uncapped for now.
- **Production (single step).** A sawmill buys 2 logs (timber) from the `market` shop with the sawmill's own account, and
  adds 1 lumber to the market's storage. One transaction. Runs through the shared shop path so the ledger tags it with
  `shopmoniker` (`shop_purchase` and `shop_sale`).
- **Not in this stage:** converting trees to logs; building stables and ships from lumber (see the deferred todo below).

## Config (`empyre.json`)

- `bank.credit_to_coin_rate`: 3, with a code default of 3. Replaces the hard-coded `exchangerate = 3` in
  `town/naturaldisasterbank.py`.
- `bank.building_seed_credits`: 3333, with a code default of 3333.
- `buildings.sawmill`: `input` `{timber: 2}`, `output` `{lumber: 1}`, `cap_per_owner_per_island` 1. Code defaults match.
- The `zoid6.json` override for `empyre` keys is covered in `player-location.md` and must apply here too.

## Lumber (`RESOURCES`, pending the market todo)

- singular `board`, plural `boards`, `ship: cargo`, default 0.
- Shop price 60, buy-back 30 (approved).

## Todo

- [ ] Add the config keys `bank.credit_to_coin_rate` and `bank.building_seed_credits` to `empyre.json`, with code defaults. Test that a missing key uses the default.
- [ ] Replace the hard-coded `exchangerate = 3` in `town/naturaldisasterbank.py` with the config key. Test the rate is read from config.
- [ ] Add `empyre.__building` (`__building.sql`): moniker, kind, location, `bankaccount` (FK to `bank.__account`), `ownermoniker` (nullable, FK to `engine.__member`), dates. Split table and view files, as other empyre tables are.
- [ ] Add the `lumber` resource to `RESOURCES` (see `market.md`).
- [ ] Seed step: create the unowned `mainland` sawmill and its account, and fund it from `zoid6_bank` (3,333 credits to 9,999 coins), in one transaction. Test: the sawmill exists, its account holds 9,999 coins, `zoid6_bank` is debited 3,333.
- [ ] Seed is idempotent: a rerun changes nothing. Test it.
- [ ] Build step: refuse a second sawmill for the same owner on the same island. Test the refusal changes nothing.
- [ ] Build step: mainland is uncapped. Test two owned sawmills at mainland both build.
- [ ] Refuse a build with no owner set in a per-island cap check (unowned buildings do not count toward anyone's cap). Test it.
- [ ] Production: `buildings.produce` (shared API). One transaction: take 2 timber from the market by buying it with the sawmill's account, add 1 lumber to the market's storage. Refuse with nothing changed if the market has too little timber, the sawmill's account is short, or the market has no lumber row.
- [ ] Test production writes both sides and both ledger rows carry `shopmoniker = 'market'`.
- [ ] Test a short input is refused with nothing changed.
- [ ] Add the `zoid6.json` override for `empyre` keys (shared with `player-location.md`).
- [ ] Full empyre suite and bbsengine6 suite before each commit. Nothing pushed.

## Deferred (own todo)

- [ ] `handbook/todo/stables-ships-from-lumber.md`: building stables and ships from lumber, and the cost rule that goes with it. Save when the sawmill is in.
- [ ] `handbook/todo/trees-to-logs.md`: converting trees to logs for an island's timber. Save when the sawmill is in.
