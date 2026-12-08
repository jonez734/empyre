-- Items carry their own price, buy price, and hotkey (handbook/todo/ironworks-data-driven.md). Idempotent.
--  - adds price, buyprice, and hotkey (one hex digit, unique)
--  - drops the unused empyre.__shop_storage.price (its role moved to __shop_item.price)
--  - backfills the two existing items: cannons 50/25, cannonballs 2/1, hotkeys assigned in name order
--    (cannonballs = 0, cannons = 1). A row that already has a value is left alone (database wins once set).

alter table empyre.__shop_item add column if not exists "price" bigint;
alter table empyre.__shop_item add column if not exists "buyprice" bigint;
alter table empyre.__shop_item add column if not exists "hotkey" char(1);

do $$
begin
    if not exists (select 1 from pg_constraint where conname = 'ck_empyre_shop_item_hotkey') then
        alter table empyre.__shop_item add constraint ck_empyre_shop_item_hotkey check ("hotkey" ~ '^[0-9A-F]$');
    end if;
    if not exists (select 1 from pg_constraint where conrelid = 'empyre.__shop_item'::regclass and contype = 'u'
                   and pg_get_constraintdef(oid) = 'UNIQUE (hotkey)') then
        alter table empyre.__shop_item add constraint uq_empyre_shop_item_hotkey unique ("hotkey");
    end if;
end $$;

update empyre.__shop_item set price = 50, buyprice = 25 where moniker = 'cannons' and price is null;
update empyre.__shop_item set price = 2,  buyprice = 1  where moniker = 'cannonballs' and price is null;
update empyre.__shop_item set hotkey = '0' where moniker = 'cannonballs' and hotkey is null;
update empyre.__shop_item set hotkey = '1' where moniker = 'cannons' and hotkey is null;

-- The shop_storage view lists its price column explicitly on existing databases, so it is dropped with the column and
-- recreated from its file (which selects s.*). Nothing else depends on it.
drop view if exists empyre.shop_storage;
alter table empyre.__shop_storage drop column if exists "price";
create or replace view empyre.shop_storage as
    select
        s.*,
        timezone(currentmember.tz, s.dateupdated) as dateupdatedlocal
    from empyre.__shop_storage as s
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;
grant select on empyre.shop_storage to web, term, sysop;
