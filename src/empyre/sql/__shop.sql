-- empyre.__shop: the Empyre Shop capability and menu route. Every Empyre Shop is also a Building. The Shop route location
-- is distinct from the Building's game-world location; the shared Shop record still owns commerce status/modulepath.
create table if not exists empyre.__shop (
    "moniker" citext not null primary key,
    "location" text,
    "datecreated" timestamptz default now(),
    constraint fk_empyre_shop_shop foreign key (moniker)
        references shop.__shop(moniker) on update cascade on delete cascade,
    constraint fk_empyre_shop_building foreign key (moniker)
        references empyre.__building(moniker) on update cascade on delete cascade
);

grant all on empyre.__shop to web, term, sysop;
