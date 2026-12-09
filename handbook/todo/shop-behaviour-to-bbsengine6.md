# Move shop behaviour (record, owner, ledger) to bbsengine6

Status: done for record, owner and ledger (bbsengine6 `adad23c`). Stock, restock and the office stay in empyre. Decided: the shop's record, owner and ledger behaviour belongs in bbsengine6. The owner must be an
engine member (`engine.__member`), since `shop.__shop.ownermoniker` already references it. Stock, restock and the office
stay in empyre until the item-table decision is made.

- [x] Add `bbsengine6/py/src/bbsengine6/shop/` with `__init__.py`, `record.py`, `owner.py`, `ledger.py`.
- [x] Owner check against `engine.__member`, with a clear refusal ("no member named X") in place of the raw FK error.
- [x] Move the record, owner and ledger tests to `bbsengine6/py/tests/`, keeping the "names no shop" checks.
- [x] Switch `empyre/shop/office.py` and `empyre/town/cannonball_db.py` to `bbsengine6.shop`.
- [x] Remove the empyre copies of `record.py`, `owner.py` and `ledger.py` once nothing imports them.
- [x] Update the docs: a bbsengine6 CHANGELOG entry and a short module note for `bbsengine6/shop/`.
- [x] Run the full bbsengine6 suite and the full empyre suite before committing.
- [x] bbsengine6 commit first (package, tests, docs). Then empyre commit (callers, removed copies, this file).
- [ ] Left open: stock, restock and office stay in empyre. Decide later whether item and stock tables move to bbsengine6.
