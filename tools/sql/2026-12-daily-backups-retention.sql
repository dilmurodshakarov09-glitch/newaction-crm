-- ============================================================================
-- daily_backups: qo'lda olingan nusxalarni 3 kundan keyin o'chirish
--  * take_daily_backup() (cron 22:00 UTC): kechki app_state + 13 jadval nusxasi 30 kun qoladi (avvalgidek).
--  * Qo'lda olingan nusxalar (kind 'app_state' ham, jadval nomi ham emas — masalan pre-*, manual-*)
--    3 kundan keyin o'chadi; bepul tarif diskini bir kechada yuklamaslik uchun bir martada ko'pi bilan 20 ta.
--  * Production'ga 2026-12-19 da qo'llangan (migratsiya daily_backups_manual_retention_3d).
--  * Rollback: 2026-12-daily-backups-retention.rollback.sql.  Test: tests/db/run.sh
-- ============================================================================
CREATE OR REPLACE FUNCTION app_private.take_daily_backup()
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare
 t text;
 tbls text[] := array['profiles','students','enrollments','payments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays'];
begin
 insert into app_private.daily_backups(kind,key,data,version)
  select 'app_state', key, data, version from app_private.app_state_store;
 foreach t in array tbls loop
  execute format('insert into app_private.daily_backups(kind,key,data) select %L, null, coalesce(jsonb_agg(to_jsonb(x)),''[]''::jsonb) from public.%I x', t, t);
 end loop;
 -- kechki zaxiralar (app_state va jadval nusxalari): 30 kun
 delete from app_private.daily_backups where taken_at < now() - interval '30 days';
 -- qo'lda olingan nusxalar (kind app_state ham, jadval nomi ham emas): 3 kun.
 -- Bepul tarif diskini bir kechada ortiqcha yuklamaslik uchun bir martada ko'pi bilan 20 ta (eng eskisidan).
 delete from app_private.daily_backups where id in (
  select id from app_private.daily_backups
   where kind <> 'app_state' and kind <> all(tbls)
     and taken_at < now() - interval '3 days'
   order by id
   limit 20);
end $function$;
