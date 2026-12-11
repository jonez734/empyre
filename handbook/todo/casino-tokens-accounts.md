# Casino setup creates accounts as tokens

Status: done in code (casino 21a07e1, bbsengine6 cd395b2). casino_bank is created as tokens. Live row needs one jam update: see below.
accounts must be `tokens`.

Facts:
- `bank.__account.currency` is `citext not null default 'credits'` (bbsengine6 `3e84b3b`, applied to live `zoid6`).
- Empyre's install sets its accounts to `coins` (`bank_install.set_empyre_currency`).
- Casino setup does not yet set `tokens`, so its accounts are created as `credits`.

- [x] In the casino repo, make the account create path set `currency = 'tokens'` for casino accounts.
- [x] Leave `jam` as `credits`: it is shared by casino and empyre.
- [x] Add a test that a new casino account is `tokens`.
- [ ] Check the existing casino accounts on `zoid6` and decide whether to convert them (needs a backup and a sysop).
- [ ] Verify on `zoid6test`.

## Live

- [ ] As jam: back up `bank`, then `update bank.__account set currency = 'tokens' where moniker = 'casino_bank';`
      (the account was created in `credits` before the code fix). Verify with `scripts/check-empyre-bringup.sql`.
