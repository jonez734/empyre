-- Bring an existing empyre.__shop_storage to the shape __shop_storage.sql defines: one row per (shop, item), keyed by
-- shopmoniker + itemmoniker, with both foreign keys, not-null keys, and modulepath. The older table keyed rows on a single
-- 'item' column with no shop. Each step runs only when its old state is present, so a re-run changes nothing. A populated
-- old table is refused rather than guessed at.
do $$
begin
    if exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__shop_storage' and column_name = 'item')
       and not exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__shop_storage' and column_name = 'itemmoniker') then
        if exists (select 1 from empyre.__shop_storage) then
            raise exception 'empyre.__shop_storage holds rows in the old shape; map them to shops by hand before migrating';
        end if;
        -- the old primary key is on item; drop it with the column
        alter table empyre.__shop_storage drop column item cascade;
    end if;
end $$;

alter table empyre.__shop_storage add column if not exists "shopmoniker" citext;
alter table empyre.__shop_storage add column if not exists "itemmoniker" citext;
alter table empyre.__shop_storage add column if not exists "modulepath" text;

do $$
begin
    if exists (select 1 from empyre.__shop_storage where shopmoniker is null or itemmoniker is null) then
        raise exception 'empyre.__shop_storage has rows without a shop or item; fix them before migrating';
    end if;
end $$;

alter table empyre.__shop_storage alter column "shopmoniker" set not null;
alter table empyre.__shop_storage alter column "itemmoniker" set not null;

do $$
begin
    if not exists (select 1 from pg_constraint where conrelid = 'empyre.__shop_storage'::regclass and contype = 'p') then
        alter table empyre.__shop_storage add primary key ("shopmoniker", "itemmoniker");
    end if;
    if not exists (select 1 from pg_constraint where conname = 'fk_empyre_shop_moniker') then
        alter table empyre.__shop_storage add constraint fk_empyre_shop_moniker
            foreign key ("shopmoniker") references empyre.__shop(moniker) on update cascade on delete cascade;
    end if;
    if not exists (select 1 from pg_constraint where conname = 'fk_empyre_shop_item') then
        alter table empyre.__shop_storage add constraint fk_empyre_shop_item
            foreign key ("itemmoniker") references empyre.__shop_item(moniker) on update cascade on delete cascade;
    end if;
end $$;
