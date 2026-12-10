# Shop float: a one-time seed from empyre_bank (matches the sawmill)

Status: open. Decided with the user.

## Decisions (do not revisit)

- A shop starts with a float from `empyre_bank`, which was funded from `zoid6_bank` at install.
- The float is a one-time seed, like the sawmill's. Install never tops it up. A shop that already has its seed is left alone.
- The float per shop comes from config: a `shops` section in `empyre.json`, keyed by shop moniker, with a code default.
- One transaction debits `empyre_bank` and credits the shop's account. A short `empyre_bank` is refused with nothing written.

## Facts

- Live `empyre_bank` holds 100,000 coins. Live shops: `ironworks` (`ironworks_bank`, 52 coins), `market` (`barbarians_bank`, 50).
- `bank_install.fund_app` funds `empyre_bank` from `zoid6_bank`.
- A shop is seeded once: an "already seeded" marker is the shop's own ledger (a `shop_float` row). Presence of that row means done.

## Config (`empyre.json`)

| Key | Value | Code default |
|---|---|---|
| `shops.ironworks.float` | 1000 | 1000 |
| `shops.market.float` | 1000 | 1000 |

The values are placeholders for the sysop to set; the defaults apply when a shop has no entry.

## Steps

- [x] Add `shop/float` reading to `empyre/shop_float.py`: `float_for(shop, path=None)` from `shops.<shop>.float`, default 1000.
- [x] Test: a shop's float is read from config; a shop with no entry gets the default; a missing file gets the default.
- [x] `create_shop_float(args, shop, pool=None)`: one transaction. If the shop has a `shop_float` ledger row, return success without
  changing anything. Otherwise debit `empyre_bank` by the float and credit the shop's account (`shop.__shop.bankaccount`) by the
  same amount, and write the ledger row `shop_float` tagged to the shop.
- [x] Test: first run credits the shop and debits `empyre_bank` by the float.
- [x] Test: a rerun changes nothing (no second credit, no second debit).
- [x] Test: `empyre_bank` short of the float is refused and nothing is written.
- [x] Test: an unknown shop is refused and nothing is written.
- [x] Wire into `__main__.py` install after the market and sawmill seeds, for `ironworks` and `market`.
- [x] Rehearse on `zoid6test` (backup first, then run, then rerun).
- [x] Live run on `zoid6` (already applied by the earlier install; verified, see below) (backup first, run, verify, rerun).
- [ ] Full empyre and bbsengine6 suites before each commit.

## Results

- Rehearsal (`zoid6test`, backup `backups/zoid6test-shop-float-pre.sql`): market seed moved 1,000 from `empyre_bank` to
  `barbarians_bank`; the rerun reported "already has its float" and changed nothing.
- Live (`zoid6`, backup `backups/zoid6-shop-float-pre.sql`): the floats were already applied by the earlier install. Each shop
  has exactly one `shop_float` credit, tagged to the shop: `ironworks` 1,000 and `market` 1,000, both debited from
  `empyre_bank`, which now holds 98,000. No second float was written.
- The pool's debit rows are untagged (the pool is not a shop); the shop's credit rows are tagged. This is the intended shape.
- Live restock check (`zoid6`, backup `backups/zoid6-restock-pre.sql`): 10 timber restocked from the market for 120 (buyprice 12).
  The market account went 1,050 to 930, timber 998 to 1,008, and the ledger row is `shop_sale` 120 tagged `market`.

