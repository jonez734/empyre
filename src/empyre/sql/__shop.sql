-- empyre.__shop: the Iron Works town row (menu wiring). The owner is not here; it lives in shop.__shop.
create table if not exists empyre.__shop (
    "moniker" citext not null primary key,
    "location" text,
    "status" text,
    "dateupdated" timestamptz,
    "modulepath" text
);

grant all on empyre.__shop to web, term, sysop;
