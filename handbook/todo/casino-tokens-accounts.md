# Casino setup creates accounts as tokens

Status: open, in the casino repo. Empyre accounts are `coins` and the shared `jam` account stays `credits`. Casino's own
accounts must be `tokens`.

Facts:
- `bank.__account.currency` is `citext not null default 'credits'` (bbsengine6 `3e84b3b`, applied to live `zoid6`).
- Empyre's install sets its accounts to `coins` (`bank_install.set_empyre_currency`).
- Casino setup does not yet set `tokens`, so its accounts are created as `credits`.

- [ ] In the casino repo, make the account create path set `currency = 'tokens'` for casino accounts.
- [ ] Leave `jam` as `credits`: it is shared by casino and empyre.
- [ ] Add a test that a new casino account is `tokens`.
- [ ] Check the existing casino accounts on `zoid6` and decide whether to convert them (needs a backup and a sysop).
- [ ] Verify on `zoid6test`.
