--\echo history
-- The history table: one row per (subject, turn, metric). turnts is the play's datelastplayed.
create table if not exists empyre.__history (
    id          bigserial primary key,
    subjecttype text        not null,
    subjectkey  citext      not null,
    turnts      timestamptz not null,
    metric      text        not null,
    value       bigint      not null,
    datecreated timestamptz not null default now(),
    unique (subjecttype, subjectkey, turnts, metric)
);

grant all on empyre.__history to term, sysop;
grant select on empyre.__history to term, web, sysop;
