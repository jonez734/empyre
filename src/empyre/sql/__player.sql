--\echo player
create table if not exists empyre.__player (
--    "id" bigserial unique primary key not null,
    "membermoniker" citext constraint fk_empyre_player_membermoniker references engine.__member(moniker) on update cascade on delete set null,
    "moniker" citext unique,
    "datelastplayed" timestamptz,
    "datecreated" timestamptz,
    "rank" bigint,
    "previousrank" bigint,
    "daterankchanged" timestamptz,
    "points" bigint,
    "datewon" timestamptz,
    "turncount" bigint,
    "attacksday" date,
    "attackstoday" bigint,
    "weatherconditions" bigint,
    "soldierpromotioncount" bigint,
    "combatvictorycount" bigint,
--    "coins" bigint,
    "beheaded" boolean,
    "training" bigint,
    "taxrate" bigint,
    "resources" jsonb
);

grant all on empyre.__player to term, sysop;
