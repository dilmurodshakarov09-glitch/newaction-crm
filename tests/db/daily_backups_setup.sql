-- Production'dagi app_private.daily_backups tuzilishining nusxasi + soxta ma'lumot (579 qator, 82 tasi o'chiriladigan)
set timezone = 'UTC';
drop schema if exists app_private cascade;
create schema app_private;
create sequence app_private.daily_backups_id_seq;
create table app_private.daily_backups (
  id bigint not null default nextval('app_private.daily_backups_id_seq'::regclass) primary key,
  taken_at timestamptz not null default now(),
  kind text not null,
  key text,
  data jsonb,
  version bigint
);
alter sequence app_private.daily_backups_id_seq owned by app_private.daily_backups.id;
create index daily_backups_taken_idx on app_private.daily_backups using btree (taken_at);

-- katta "darslar banki" (toast'ga tushadi)
create or replace function pg_temp.bank(n int) returns jsonb language sql as
$$ select jsonb_build_object('lessons', (select jsonb_agg(md5(random()::text || g)) from generate_series(1, n) g)) $$;

-- 1) 200 ta kechki app_state nusxa (10 kun x 20 kalit), darslar banki kaliti ham bor -> QOLADI
insert into app_private.daily_backups (taken_at, kind, key, data, version)
select timestamptz '2026-12-10 22:00+00' + (d || ' days')::interval, 'app_state',
       case when k = 1 then 'newActionContentV1' else 'newActionKey' || k end,
       case when k = 1 then pg_temp.bank(2000) else jsonb_build_object('v', k) end, d
from generate_series(0, 9) d, generate_series(1, 20) k;

-- 2) 130 ta jadval nusxasi, key = NULL -> QOLADI
insert into app_private.daily_backups (taken_at, kind, key, data)
select timestamptz '2026-12-10 22:00+00' + (d || ' days')::interval, t, null, jsonb_build_array(d)
from generate_series(0, 9) d,
     unnest(array['profiles','students','enrollments','payments','attendance','manual_grades','daily_points',
                  'leads','expenses','study_groups','branches','rooms','holidays']) t;

-- 3) 82 ta qo'lda olingan darslar banki nusxasi, 15-17 dekabr -> O'CHADI
insert into app_private.daily_backups (taken_at, kind, key, data, version)
select timestamptz '2026-12-15 08:00+00' + (g * 40 || ' minutes')::interval, 'pre-l' || g, 'newActionContentV1',
       pg_temp.bank(8000), 200 + g
from generate_series(1, 82) g;

-- 4) chegaradagi va boshqa qatorlar -> QOLADI
insert into app_private.daily_backups (taken_at, kind, key, data, version) values
  ('2026-12-18 00:00:00+00', 'pre-edge', 'newActionContentV1', pg_temp.bank(500), 290),   -- aynan 18-dekabr 00:00
  ('2026-12-16 10:00+00', 'pre-fix-balance', 'newActionStudentLedgerV1', '{"a":1}', 1),     -- boshqa kalit
  ('2026-12-16 11:00+00', 'pre-module-backfill', null, '{"b":2}', null),                    -- key NULL, qo'lda
  ('2026-12-16 12:00+00', 'app_state', 'newActionContentV1', pg_temp.bank(500), 250);       -- app_state, eski

-- 5) 18-dekabrdan keyingi qo'lda nusxalar -> QOLADI (jami 497 qolishi uchun 163 ta)
insert into app_private.daily_backups (taken_at, kind, key, data, version)
select timestamptz '2026-12-18 09:00+00' + (g || ' minutes')::interval, 'pre-new' || g,
       case when g % 3 = 0 then 'newActionContentV1' else 'newActionOther' end,
       pg_temp.bank(50), 300 + g
from generate_series(1, 163) g;
