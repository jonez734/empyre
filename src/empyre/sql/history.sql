--\echo history
-- A generic per-turn history, long format: one row per (subject, turn, metric). New metrics are new metric strings, not
-- columns. subjecttype/subjectkey let islands, players, and later empire summaries share the table.
-- turnts is the play's datelastplayed (play.py), not turncount: turncount can move backward and caps at 99.
-- Re-running a play upserts its values rather than doubling them.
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

create or replace view empyre.history as
    select
        h.*,
        timezone(currentmember.tz, h.datecreated) as datecreatedlocal
    from empyre.__history as h
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

-- Pivot: one row per subject and turn, each metric in its own column. A metric with no row reads as 0.
create or replace view empyre.history_turn as
    select
        subjecttype,
        subjectkey,
        turnts,
        coalesce(sum(value) filter (where metric = 'births'), 0)         as births,
        coalesce(sum(value) filter (where metric = 'natural_deaths'), 0) as natural_deaths,
        coalesce(sum(value) filter (where metric = 'captured'), 0)       as captured,
        coalesce(sum(value) filter (where metric = 'colony'), 0)         as colony
    from empyre.__history
    group by subjecttype, subjectkey, turnts
;

grant select on empyre.__history to term, web, sysop;
grant select on empyre.history to term, web, sysop;
grant select on empyre.history_turn to term, web, sysop;
grant all on empyre.history to term, sysop;
grant all on empyre.history_turn to term, sysop;
