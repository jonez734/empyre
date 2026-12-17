# Empyre Shops and Buildings

## Entity model

Every Empyre Shop is a Building with an optional commerce capability. This is
an Empyre-specific rule; other bbsengine6 consumers can use shared Shop records
without an Empyre Building.

- `empyre.__building` is canonical for a facility's moniker, kind, game-world
  location, owner, and bank account.
- `shop.__shop` is the shared bbsengine6 Shop capability. Its account and owner
  values mirror the Building because shared Shop/Office APIs need them; Empyre
  does not treat them as independent sources of identity.
- `empyre.__shop` is the Empyre menu binding. Its `location` is a routing value,
  distinct from the Building's game-world location.
- Sawmill is a Building only. Market and Iron Works are Buildings with Shop
  capabilities.

`empyre.building` is the singular lifecycle API over these records. It accepts a
caller-owned connection so Building, Shop, and Bank writes remain in the
caller’s transaction. Use `ensure_shop()` for a Shop-capable Building,
`ensure()` for a Building-only facility, `get()` / `list_buildings()` to read,
`bank_account()` for the canonical account, and `set_owner()` / `clear_owner()`
for transactional ownership changes. `shop_consistency_error()` reports a
missing or divergent extension;
runtime code must refuse inconsistent records rather than pick one silently.

## Install and migration

The ordered install steps create SQL objects, backfill Building rows from
existing Empyre Shop and shared Shop records, then ensure Shop-enabled Buildings
and items. `migrate_shop_buildings.sql` is idempotent and adds the foreign key
from `empyre.__shop` to `empyre.__building` after backfill. Existing menu-route
locations remain in `empyre.__shop`.

Each Building has one bank account. A Sawmill's seed is a one-time transfer from
the credits pool; Market and Iron Works floats are one-time transfers from
`empyre_bank`. Adding a Shop capability never creates or funds a second account.
Install steps use the caller's connection and do not commit independently.

## Runtime transaction rules

- Use `bbsengine6.shop` for Shop price validation and Shop stock changes.
- Use `bbsengine6.bank.BankService` through Empyre's transaction core for coin
  movements. Keep the Bank legs and inventory updates in one DB transaction.
- `trade_core.transact_shop_trade()` joins `bbsengine6.shop.trade` to Empyre's
  locked player-resource stock and BankService coin leg. The caller locks the
  player resource first, resolves the canonical Building counterparty, then
  owns commit/rollback for the whole transaction.
- Resolve each Building's counterparty from `empyre.building.bank_account()`;
  the shared Shop reference must agree.
- Sawmill production locks all relevant Market stock before any Bank account
  lock and updates stock/coins atomically.
- Preserve the Market's holding-scaled menu quote. Its Shop item prices remain
  fixed values for shared stock and production flows. Land is a bank-backed
  exchange and is not a stocked Shop item.
- Realtor Advice's foundry, mill, and market offers use the Market Shop stock
  and transaction path while retaining their holding-scaled quotes.

## Iron Works module boundary

- `empyre.town.ironworks.service` is UI-neutral. It exposes catalog, quote,
  inventory, owner/account, restock, buy, and sell operations as data/results;
  it does not import terminal I/O.
- `empyre.town.ironworks.main` is the terminal adapter: prompts, confirmation,
  completion, stock/help presentation, and Shop Office dispatch.
- The Iron Works item prompt resolves case-insensitively: exact monikers first,
  then unique prefixes. If an exact moniker is also a prefix of a longer item,
  it asks for confirmation; ambiguous shorter prefixes show the matching names.
- `empyre.town.ironworks.seed` contains install/catalog configuration only.
- `ironworks.main` remains the stable Shop modulepath/runmodule target. Future
  Tk/GTK clients should call `service` directly rather than importing `main`.

## Ship menu

The Ship action menu (`empyre.ship.main`) declares `MenuOption`s and reads them
through `bbsengine6.menu_next.read_menu(mode="listbox")`. It uses the shared
`bbsengine6.listbox` widget: arrow/Enter navigation, one-letter option shortcuts,
and `X` as the Escape fallback. `Q` remains an alias for `X`. The listbox mode
contract is documented in the [BBS Engine menu_next spec](../../../bbsengine6/handbook/specs/menu_next.md).
Ship opts into `drawshadow=True`; the frame remains enabled and the default
shadow offset is one cell left and one cell down.

The Ship load-resource selector starts filtered to resources with a non-null
`ship` capability. `F` toggles between that view and all resources; non-shippable
rows remain disabled. A temporary bottombar object fragment reports the active
filter state and is removed when the selector returns.

Startup verification checks the expected Shop/Building links, owner/account
parity, routing rows, required accounts, and Shop SQL objects. Repairs belong to
the explicit install/migration path, not startup.
