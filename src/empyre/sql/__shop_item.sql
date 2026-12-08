create table if not exists empyre.__shop_item (
    "moniker" citext not null primary key,
    "location" text,
    "status" text,
    "ownermoniker" citext constraint fk_empyre_shop_owner references empyre.__player(moniker) on update cascade on delete set null,
    "dateupdated" timestamptz,
    "modulepath" text,
    "price" bigint,
    "buyprice" bigint,
    "hotkey" char(1) constraint ck_empyre_shop_item_hotkey check ("hotkey" ~ '^[0-9A-F]$'),
    unique ("hotkey")
);

grant all on empyre.__shop_item to web, term, sysop;
