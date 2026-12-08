-- Rename empyre.__player.datepromoted to daterankchanged (the repo's name; player.sql). Idempotent: a database that already
-- has daterankchanged is left alone. The empyre.player view is rebuilt with the new name, since views keep the columns they
-- were created with, and it also picks up attacksday and attackstoday.
do $$
begin
    if exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__player' and column_name = 'datepromoted')
       and not exists (select 1 from information_schema.columns
               where table_schema = 'empyre' and table_name = '__player' and column_name = 'daterankchanged') then
        alter table empyre.__player rename column datepromoted to daterankchanged;
    end if;
end $$;

drop view if exists empyre.player;
create view empyre.player as
    select
        p.*,
        timezone(currentmember.tz, datelastplayed) as datelastplayedlocal,
        timezone(currentmember.tz, daterankchanged) as daterankchangedlocal
    from empyre.__player as p
    left outer join engine.__member as currentmember on (currentmember.loginid = CURRENT_USER)
;

grant all on empyre.__player to term, sysop;
grant select on empyre.player to web, term, sysop;
grant select on empyre.player to empyre_member;
