create table if not exists empyre.__shop_storage (
    "shopmoniker" citext not null constraint fk_empyre_shop_moniker references empyre.__shop(moniker) on update cascade on delete cascade,
    "itemmoniker" citext not null constraint fk_empyre_shop_item references empyre.__shop_item(moniker) on update cascade on delete cascade,
    "count" bigint not null default 0 check ("count" >= 0),
    "dateupdated" timestamptz,
    "price" bigint,
    "modulepath" text,
    primary key ("shopmoniker", "itemmoniker")
);

grant all on empyre.__shop_storage to term, sysop;
grant select on empyre.__shop_storage to term, web, sysop;

-- An existing table predates the key: add it once, so a re-run of the install changes nothing.
do $$
begin
    if not exists (select 1 from pg_constraint where conrelid = 'empyre.__shop_storage'::regclass and contype = 'p') then
        alter table empyre.__shop_storage add primary key (shopmoniker, itemmoniker);
    end if;
end $$;
