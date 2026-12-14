-- Read-only trace of every ledger row on zoid6_bank, in order. Explains the pool's balance from its issues and debits.
-- Run by a role that can read bank (jam or zoid6). Changes nothing.
--   psql -d zoid6 -f scripts/check-zoid6-pool-ledger.sql

select t.id, t.dateposted, t.transactiontype, t.amount, t.relatedmoniker, t.description
from bank.__transaction t
join bank.__account a on a.id = t.accountid
where a.moniker = 'zoid6_bank'
order by t.id;

-- Reconcile: the pool balance must equal issued minus everything debited. Any difference means a write bypassed the ledger.
select
  (select balance from bank.__account where moniker = 'zoid6_bank') as balance,
  (select coalesce(sum(t.amount), 0) from bank.__transaction t join bank.__account a on a.id = t.accountid
     where a.moniker = 'zoid6_bank' and t.transactiontype = 'issue') as issued,
  (select coalesce(sum(t.amount), 0) from bank.__transaction t join bank.__account a on a.id = t.accountid
     where a.moniker = 'zoid6_bank' and t.transactiontype in ('allocate_out', 'building_seed', 'remove')) as debited;
