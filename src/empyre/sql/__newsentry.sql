--\echo newsentry
create table if not exists empyre.__newsentry (
    "id" bigserial not null unique primary key,
    "message" text,
    "status" text,
    "datecreated" timestamptz,
    "playermoniker" citext references empyre.__player(moniker) on update cascade on delete set null,
    "membermoniker" citext references engine.__member(moniker) on update cascade on delete set null
);



grant all on empyre.__newsentry to term, sysop;
