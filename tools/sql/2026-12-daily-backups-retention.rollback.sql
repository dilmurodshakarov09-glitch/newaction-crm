-- Rollback: take_daily_backup() 2026-12-19 dagi o'zgarishdan oldingi holati (faqat 30 kunlik o'chirish).
CREATE OR REPLACE FUNCTION app_private.take_daily_backup()
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare t text;
begin
 insert into app_private.daily_backups(kind,key,data,version)
  select 'app_state', key, data, version from app_private.app_state_store;
 foreach t in array array['profiles','students','enrollments','payments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays'] loop
  execute format('insert into app_private.daily_backups(kind,key,data) select %L, null, coalesce(jsonb_agg(to_jsonb(x)),''[]''::jsonb) from public.%I x', t, t);
 end loop;
 delete from app_private.daily_backups where taken_at < now() - interval '30 days';
end $function$;
