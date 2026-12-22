-- 2026-12-login-guard.sql ni qaytarish: PIN xeshlari auth.users'ga qaytadi (hamma o'zining amaldagi paroli bilan to'g'ridan-to'g'ri kiradi).
do $$ begin
 if exists(select 1 from pg_namespace where nspname='cron') then perform cron.unschedule(jobid) from cron.job where jobname='login-seal'; end if;
end $$;
update auth.users a set encrypted_password=s.hash from app_private.login_secrets s where s.uid=a.id and s.auth_hash=a.encrypted_password;
drop function if exists public.login_start(text,text);
drop function if exists app_private.login_seal(boolean);
drop function if exists app_private.login_seal_one(uuid,text);
drop table if exists app_private.login_secrets, app_private.login_attempts, app_private.login_cfg;
