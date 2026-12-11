-- Read-only: confirm zoid6 --install issued the pool. Run as jam (opencode cannot read bank.__account).
select moniker, currency, balance from bank.__account where moniker = 'zoid6_bank';
select t.transactiontype, t.amount, t.dateposted
  from bank.__transaction t join bank.__account a on a.id = t.accountid
 where a.moniker = 'zoid6_bank' order by t.id;
