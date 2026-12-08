create table if not exists empyre.__shop_storage (
    "shopmoniker" citext constraint fk_empyre_shop_moniker references empyre.__shop(moniker) on update cascade on delete cascade,
    "itemmoniker" citext constraint fk_empyre_shop_item references empyre.__shop_item(moniker) on delete cascade on delete cascade,
    "count" bigint not null default 0 check ("count" >= 0),
    "dateupdated" timestamptz,
    "price" bigint,
    "modulepath" text
);

grant all on empyre.__shop_storage to term, sysop;
grant select on empyre.__shop_storage to term, web, sysop;
