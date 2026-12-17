-- Backfill the Empyre Building base for every Empyre Shop and enforce the
-- one-to-one Shop extension link. Existing Shop account/owner fields are the
-- source only when the Building row is absent; conflicting existing Building
-- identities are refused rather than silently changing the account.

do $$
declare
    orphans text;
begin
    select string_agg(t.moniker::text, ', ') into orphans
    from empyre.__shop as t
    left join shop.__shop as s on s.moniker = t.moniker
    where s.moniker is null or s.bankaccount is null;
    if orphans is not null then
        raise exception 'Empyre Shop row(s) lack a shared Shop record/account: %', orphans;
    end if;
end $$;

insert into empyre.__building (moniker, kind, location, bankaccount, ownermoniker)
select t.moniker,
       t.moniker::text,
       coalesce(nullif(t.location, ''), 'town'),
       s.bankaccount,
       s.ownermoniker
from empyre.__shop as t
join shop.__shop as s on s.moniker = t.moniker
on conflict (moniker) do nothing;

do $$
declare
    mismatches text;
begin
    select string_agg(t.moniker::text, ', ') into mismatches
    from empyre.__shop as t
    join shop.__shop as s on s.moniker = t.moniker
    left join empyre.__building as b on b.moniker = t.moniker
    where b.moniker is null
       or b.bankaccount is distinct from s.bankaccount
       or b.ownermoniker is distinct from s.ownermoniker;
    if mismatches is not null then
        raise exception 'Empyre Shop/Building account or owner mismatch: %; reconcile before rerunning', mismatches;
    end if;
end $$;

do $$
begin
    if not exists (
        select 1 from pg_constraint
        where conrelid = 'empyre.__shop'::regclass and conname = 'fk_empyre_shop_building'
    ) then
        alter table empyre.__shop
            add constraint fk_empyre_shop_building foreign key (moniker)
            references empyre.__building(moniker) on update cascade on delete cascade;
    end if;
end $$;
