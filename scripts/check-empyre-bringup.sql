-- Read-only: the state after a from-scratch bring-up (bed, zoid6, empyre, casino). Run as jam; opencode cannot read bank or shop.
select 'balances' as check, moniker, currency, balance from bank.__account
 where moniker in ('zoid6_bank','empyre_bank','casino_bank','ironworks_bank','barbarians_bank','sawmill_mainland_1') order by moniker;
select 'buildings' as check, moniker, kind, location, ownermoniker from empyre.__building;
select 'floats' as check, shopmoniker, amount from bank.__transaction where transactiontype = 'shop_float' order by id;
select 'iron works items' as check, i.moniker, i.hotkey, i.price, i.buyprice, s.count
  from shop.__shop_item i left join shop.__shop_storage s on s.itemmoniker = i.moniker and s.shopmoniker = 'ironworks'
 where i.moniker in ('cannons','cannonballs') order by i.moniker;
select 'market stock' as check, itemmoniker, count from shop.__shop_storage where shopmoniker = 'market' order by itemmoniker;
-- casino: its account must exist and hold its allocation (zoid6.json casino: 100000). If it is missing, rerun casino --install as jam.
select 'casino funding' as check, moniker, currency, balance from bank.__account where moniker = 'casino_bank';
