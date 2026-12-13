-- empyre.__shop references shop.__shop: the FK, and the shop's own columns move to shop.__shop (the shared record).
-- For a live database created before this change. A fresh install gets the same shape from __shop.sql.
--
-- Order matters. The FK needs every empyre.__shop moniker to exist in shop.__shop, so the migration first refuses,
-- with a message, when one does not. Nothing is changed in that case. Re-running is safe: each step checks its old state.
--
-- Run by a role that owns empyre and shop (zoid6 or jam), after a backup. opencode does not run this.

-- 1. Refuse, before any change, if a town row has no shared shop record.
do $$
declare
    orphans text;
begin
    select string_agg(t.moniker::text, ', ') into orphans
    from empyre.__shop as t
    where not exists (select 1 from shop.__shop as s where s.moniker = t.moniker);
    if orphans is not null then
        raise exception 'empyre.__shop has moniker(s) with no shop.__shop row: %. Create them in shop.__shop first (ensure_shop), then re-run.', orphans;
    end if;
end $$;

-- 2. The foreign key (added once).
do $$
begin
    if not exists (select 1 from pg_constraint where conname = 'fk_empyre_shop_shop') then
        alter table empyre.__shop
            add constraint fk_empyre_shop_shop foreign key (moniker)
            references shop.__shop(moniker) on update cascade on delete cascade;
    end if;
end $$;

-- 3. The town row keeps only moniker, location and datecreated. The shop's own columns now live in shop.__shop.
--    Dropped only when present, so a re-run is a no-op.
alter table empyre.__shop drop column if exists status;
alter table empyre.__shop drop column if exists modulepath;
alter table empyre.__shop drop column if exists dateupdated;
alter table empyre.__shop alter column datecreated set default now();

-- 4. The view follows the two tables. It is dropped and recreated, as in shop.sql.
drop view if exists empyre.shop;
create view empyre.shop as
    select
        s.moniker,
        t.location,
        s.bankaccount,
        s.ownermoniker,
        s.status,
        s.modulepath,
        s.dateupdated,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal,
        timezone(currentmember.tz, t.datecreated) as datecreatedlocal
    from shop.__shop as s
    join empyre.__shop as t on (t.moniker = s.moniker)
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant select on empyre.shop to web, term, sysop;
