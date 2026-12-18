-- Orqaga qaytarish: app_state yana oddiy jadval, filtrlash o'chadi
begin;
drop trigger if exists app_state_view_dml on public.app_state;
drop view if exists public.app_state;
alter table app_private.app_state_store set schema public;
alter table public.app_state_store rename to app_state;
grant all on public.app_state to anon, authenticated, service_role;
create or replace function public.state_put(p_key text, p_data jsonb, p_version bigint) returns bigint
language plpgsql security definer set search_path to '' as $function$
declare cur bigint;
begin
 if p_key !~ '^newAction[A-Za-z0-9_\-]{1,80}$' then raise exception 'Kalit noto‘g‘ri'; end if;
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if octet_length(p_data::text) > 8000000 then raise exception 'Ma’lumot juda katta'; end if;
 select version into cur from public.app_state where key=p_key for update;
 if not found then
  if coalesce(p_version,0) <> 0 then raise exception 'conflict' using errcode='40001'; end if;
  insert into public.app_state(key,data,version,updated_by) values(p_key,p_data,1,auth.uid());
  return 1;
 end if;
 if cur <> p_version then raise exception 'conflict' using errcode='40001'; end if;
 update public.app_state set data=p_data, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;
create or replace function public.state_del(p_key text) returns void
language plpgsql security definer set search_path to '' as $function$
begin
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 delete from public.app_state where key=p_key;
end $function$;
do $$
declare r record; def text;
begin
 for r in select p.oid from pg_proc p join pg_namespace n on n.oid=p.pronamespace
   where n.nspname in ('public','app_private') and p.prokind='f' and p.prosrc ~ 'app_private\.app_state_store'
     and p.proname not in ('state_view','state_merge','app_state_view_dml')
 loop
  def := regexp_replace(pg_get_functiondef(r.oid), 'app_private\.app_state_store', 'public.app_state', 'g');
  execute def;
 end loop;
end $$;
drop function if exists app_private.app_state_view_dml(), app_private.state_view(text,jsonb), app_private.state_merge(text,jsonb,jsonb), app_private.st_can_read(text);
-- PostgREST sxema keshini yangilash
notify pgrst, 'reload schema';
commit;
