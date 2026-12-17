# Iron Works inventory and accounting view

Status: the dedicated `V` info panel was superseded by the generic Shop Office.

The Iron Works menu's `O` entry calls `bbsengine6.shop.office`. An owner or sysop can use `I` for detailed inventory and
`L` for the Shop ledger; the sysop-only `R` option restocks through the shared Shop API. The Office reads the canonical
`shop.__shop`, `shop.__shop_item`, `shop.__shop_storage`, and Shop-tagged Bank ledger rows. Empyre supplies the owner
synchronization callback so the Shop record and Building remain consistent.

The terminal adapter is `src/empyre/town/ironworks/main.py::run_office`; the transaction/catalog boundary is
`src/empyre/town/ironworks/service.py`. The old standalone info screen and its `V` menu option are not part of the current
menu contract.

## Verification

- [x] Owner/sysop access is checked by the generic Shop Office before inventory or ledger data is read.
- [x] `test_shop_office.py`, `test_shop_ledger.py`, Iron Works service tests, and `test_ironworks_owner_shared_record.py`
      cover the shared Office and Empyre ownership binding.
- [ ] Check the inventory, ledger, and owner-visible Office flow in a connected session.
