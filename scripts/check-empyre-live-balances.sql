-- Read-only check of empyre's install end state on a live database. Run by a role that can read bank and shop
-- (jam or zoid6). Changes nothing.
--   psql -d zoid6 -f scripts/check-empyre-live-balances.sql

\echo '== accounts (expect: zoid6_bank credits; empyre_bank, ironworks_bank, barbarians_bank, sawmill_mainland_1 coins)'
select moniker, balance, currency
from bank.__account
where moniker in ('zoid6_bank', 'empyre_bank', 'ironworks_bank', 'barbarians_bank', 'sawmill_mainland_1')
order by moniker;

\echo '== shops (expect: ironworks on ironworks_bank; market on barbarians_bank)'
select moniker, bankaccount, status, ownermoniker
from shop.__shop
order by moniker;

\echo '== town rows (expect: ironworks and market)'
select moniker, location
from empyre.__shop
order by moniker;

\echo '== empyre schema (expect: 21 tables, owned by zoid6)'
select count(*) as tables from information_schema.tables where table_schema = 'empyre';
select nspname, pg_get_userbyid(nspowner) as owner from pg_namespace where nspname = 'empyre';

\echo '== pool ledger (expect: issue, allocate_out, building_seed, shop_float rows only)'
select t.transactiontype, count(*), sum(t.amount)
from bank.__transaction t
join bank.__account a on a.id = t.accountid
where a.moniker = 'zoid6_bank'
group by t.transactiontype
order by 1;
