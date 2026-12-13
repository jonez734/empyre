-- empyre.__shop: the empyre town row for a shop (menu wiring and location). empyre references shop, never the reverse.
-- The shop's own record (status, modulepath, owner, bank account, dateupdated) lives in shop.__shop (bbsengine6).
-- A live database that still has the old columns is migrated by empyre/sql/migrations/shop-town-references-shop.sql.
create table if not exists empyre.__shop (
    "moniker" citext not null primary key
        constraint fk_empyre_shop_shop references shop.__shop(moniker) on update cascade on delete cascade,
    "location" text,
    "datecreated" timestamptz default now()
);

grant all on empyre.__shop to web, term, sysop;
