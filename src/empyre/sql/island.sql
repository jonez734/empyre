--\echo island
-- "resources" (jsonb) keys, from the archive's stats screen (mdl.emp.delx3.txt:50029-50037), island column:
--   serfs      x(20)   island serfs (also used by points and the win test)
--   soldiers   x(22)   island soldiers
--   grain      x(18)   island grain
--   horses     x(24)   island horses
--   exports    x(26)   island exports
--   spices     x(25)   island spices
-- Keys are not enforced by the database. Player.islandserfs (points, win test) is not loaded from here yet.
create table if not exists empyre.__island (
    "moniker" citext unique not null primary key,
    "playermoniker" citext constraint fk_empyre_island_playermoniker references empyre.__player(moniker) on update cascade on delete set null,
    "resources" jsonb,
    "status" text,
    "datediscovered" timestamptz,
    "discoveredbymoniker" citext constraint fk_empyre_island_discoveredbymoniker references empyre.__player(moniker) on update cascade on delete set null,
    -- The sea the island was sighted from. Islands sit on the sea grid like ships do (see ship/sail.py SEAS).
    "location" text,
    -- The island's size in acres, drawn at claim between empyre.json island.min_acres and island.max_acres.
    "acres" bigint
);
-- Existing databases: ALTER TABLE empyre.__island ADD COLUMN location text;
-- Existing databases: ALTER TABLE empyre.__island ADD COLUMN acres bigint;
-- Existing databases: ALTER TABLE empyre.__island RENAME COLUMN name TO moniker;

grant all on empyre.__island to term, sysop;

create or replace view empyre.island as
    select
        i.*,
        timezone(currentmember.tz, i.datediscovered) as datediscoveredlocal
    from empyre.__island as i
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

grant select on empyre.__island to term, web, sysop;
grant all on empyre.__island to term, sysop;
