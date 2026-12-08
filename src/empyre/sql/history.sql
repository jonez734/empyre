--\echo history
-- The history views: the history rows in the player's timezone, and the per-turn pivot with the turn in the
-- player's timezone. The table is in __history.sql.
create or replace view empyre.history as
    select
        h.*,
        timezone(currentmember.tz, h.datecreated) as datecreatedlocal
    from empyre.__history as h
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
;

drop view if exists empyre.history_turn;
create view empyre.history_turn as
    select
        h.subjecttype,
        h.subjectkey,
        h.turnts,
        timezone(currentmember.tz, h.turnts) as turntslocal,
        coalesce(sum(h.value) filter (where h.metric = 'births'), 0)         as births,
        coalesce(sum(h.value) filter (where h.metric = 'natural_deaths'), 0) as natural_deaths,
        coalesce(sum(h.value) filter (where h.metric = 'captured'), 0)       as captured,
        coalesce(sum(h.value) filter (where h.metric = 'colony'), 0)         as colony
    from empyre.__history as h
    left join engine.__member as currentmember on (currentmember.loginid = current_user)
    group by h.subjecttype, h.subjectkey, h.turnts, currentmember.tz
;

grant select on empyre.history to term, web, sysop;
grant select on empyre.history_turn to term, web, sysop;
