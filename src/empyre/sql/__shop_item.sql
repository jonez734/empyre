create table if not exists empyre.__shop_item (
    "moniker" citext not null primary key,
    "location" text,
    "status" text,
    "ownermoniker" citext constraint fk_empyre_shop_owner references empyre.__player(moniker) on update cascade on delete set null,
    "dateupdated" timestamptz,
    "modulepath" text
);

grant all on empyre.__shop to web, term, sysop;
