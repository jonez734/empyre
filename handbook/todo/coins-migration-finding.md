# Step 7 (coin migration): premise does not hold

The plan assumed a player's coins were a separate store that could be moved into empyre_bank once.

What the code and zoid6test show:

- `empyre.sync_player_coins` sets `player.coins` from `bank.get_balance(player.moniker)`. The bank
  balance for the player's own moniker is already the source of their coins. `player.coins` is a cache.
- The `coins` entry in player RESOURCES is not a stored column; zoid6test's only player has no coin
  value in `resources`.
- `empyre_bank` is the empyre app pool (funded by `empyre --install`), a different account from each
  player's moniker balance. Moving "coins" into it would mean taking money out of players' own accounts,
  which is not a migration anyone has decided on.

So there is nothing to convert: each player's coins already live in the bank under their own moniker.

Decision needed (owner): is any step needed for existing players at all, or does the ledger already
cover coins? If the intent was that empyre's game economy should be drawn from empyre_bank, that is a
new rule (who pays, from where) and needs its own plan. No migration code was written.
