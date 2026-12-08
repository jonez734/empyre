-- Attacks per day (handbook/todo/attacks-per-day.md). Idempotent: safe to run more than once.
-- attacksday is the calendar day the count belongs to; attackstoday is attacks made on that day.
alter table empyre.__player add column if not exists attacksday date;
alter table empyre.__player add column if not exists attackstoday bigint;
