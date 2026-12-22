-- 2026-12-ds-events.sql ni qaytarish: hodisalar yana qatorning o'ziga («events») qo'yiladi, funksiyalar 2026-12-22 (save-load) holatiga qaytadi.
-- Yangi sahifalar ds_pull/ds_put topilmasa (PGRST202) o'zi eski yo'lga o'tadi — sahifalarni qaytarish shart emas.
begin;
lock table app_private.app_state_store in share row exclusive mode;
drop trigger if exists st_zz_ds_split on app_private.app_state_store;
update app_private.app_state_store set data = app_private.ds_full(data) where key='newActionDirectorSharedV1' and jsonb_typeof(data)='object';
do $chk$ begin
 if (select count(*) from app_private.ds_events where not del) <> coalesce((select jsonb_array_length(data->'events') from app_private.app_state_store where key='newActionDirectorSharedV1' and jsonb_typeof(data)='object'),0) then raise exception 'hodisalar soni mos emas'; end if;
end $chk$;
create or replace view public.app_state with (security_barrier=true) as
 select s.key, app_private.state_view(s.key, s.data) as data, s.version, s.updated_at, s.updated_by
 from app_private.app_state_store s where app_private.st_can_read(s.key);

create or replace function public.state_put(p_key text, p_data jsonb, p_version bigint) returns bigint
language plpgsql security definer set search_path to '' as $function$
declare cur bigint; curdata jsonb; nd jsonb;
begin
 if p_key !~ '^newAction[A-Za-z0-9_\-]{1,80}$' then raise exception 'Kalit noto‘g‘ri'; end if;
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if octet_length(p_data::text) > 8000000 then raise exception 'Ma’lumot juda katta'; end if;
 select version, data into cur, curdata from app_private.app_state_store where key=p_key for update;
 if not found then
  if coalesce(p_version,0) <> 0 then raise exception 'conflict' using errcode='40001'; end if;
  insert into app_private.app_state_store(key,data,version,updated_by) values(p_key,app_private.state_merge(p_key,null,p_data),1,auth.uid());
  return 1;
 end if;
 if cur <> p_version then raise exception 'conflict' using errcode='40001'; end if;
 if p_key = 'newActionContentV1' then nd := app_private.st_content_merge(curdata, p_data);
 else nd := app_private.state_merge(p_key,curdata,p_data); end if;
 if nd = curdata then return cur; end if;
 -- avtomatik nusxalar: faqat hisoblangan vaqt («at») farq qilsa — o'zgarish yo'q
 if p_key in ('newActionStudentLedgerV1','newActionStaffRatingPubV1') and jsonb_typeof(nd)='object' and jsonb_typeof(curdata)='object' and nd - 'at' = curdata - 'at' then return cur; end if;
 update app_private.app_state_store set data=nd, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;

CREATE OR REPLACE FUNCTION public.student_put(p_key text, p_data jsonb)
 RETURNS bigint
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare pid text := app_private.student_pid(); cur jsonb; nv jsonb; myg jsonb; me_name text; dk jsonb; ver bigint;
begin
 if pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 if octet_length(p_data::text) > 6000000 then raise exception 'Ma’lumot juda katta'; end if;
 insert into app_private.app_state_store(key,data,version) values(p_key,'{}'::jsonb,0) on conflict(key) do nothing;
 select data into cur from app_private.app_state_store where key=p_key for update;
 cur := coalesce(cur,'{}'::jsonb);
 if p_key in ('newActionStudentAppV1','newActionWordTestV1') then
  if p_data->'u'->pid is null then return null; end if;
  nv := jsonb_set(case when jsonb_typeof(cur->'u')='object' then cur else cur||'{"u":{}}'::jsonb end, array['u',pid], p_data->'u'->pid, true);
 elsif p_key='newActionSpeakAudioV1' then
  nv := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(cur) as t(k,v) where k not like pid||'|%')
     || (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(p_data,'{}'::jsonb)) as t(k,v) where k like pid||'|%');
 elsif p_key='newActionStudentWorksV1' then
  nv := cur || jsonb_build_object('items',
    (select coalesce(jsonb_agg(case when w->>'studentId'=pid and n.x is not null then w || jsonb_strip_nulls(jsonb_build_object('dispute',n.x->'dispute','status',case when n.x ? 'dispute' and not (w ? 'dispute') then n.x->'status' end)) else w end),'[]'::jsonb)
      from jsonb_array_elements(coalesce(cur->'items','[]'::jsonb)) w left join lateral (select y as x from jsonb_array_elements(coalesce(p_data->'items','[]'::jsonb)) y where y->>'id'=w->>'id' limit 1) n on true)
    || (select coalesce(jsonb_agg(y),'[]'::jsonb) from jsonb_array_elements(coalesce(p_data->'items','[]'::jsonb)) y where y->>'studentId'=pid and not exists(select 1 from jsonb_array_elements(coalesce(cur->'items','[]'::jsonb)) w where w->>'id'=y->>'id')));
 elsif p_key='newActionDirectorSharedV1' then
  dk := cur;
  select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=pid;
  select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=pid;
  -- o'z rasmi
  nv := jsonb_set(dk,'{people}',(select coalesce(jsonb_agg(case when x->>'id'=pid then (x - 'photo') || jsonb_strip_nulls(jsonb_build_object('photo',(select y->'photo' from jsonb_array_elements(coalesce(p_data->'people','[]'::jsonb)) y where y->>'id'=pid limit 1))) else x end),'[]'::jsonb) from jsonb_array_elements(coalesce(dk->'people','[]'::jsonb)) x));
  -- o'z yozilishlaridagi to'lov va'dasi
  nv := jsonb_set(nv,'{enrollments}',(select coalesce(jsonb_agg(case when e->>'personId'=pid and n.y is not null then (e - 'payPromise' - 'payPromiseBy') || jsonb_strip_nulls(jsonb_build_object('payPromise',n.y->'payPromise','payPromiseBy',n.y->'payPromiseBy')) else e end),'[]'::jsonb)
     from jsonb_array_elements(coalesce(nv->'enrollments','[]'::jsonb)) e left join lateral (select y from jsonb_array_elements(coalesce(p_data->'enrollments','[]'::jsonb)) y where y->>'id'=e->>'id' limit 1) n on true));
  -- hodisalar: o'z guruh xabarlarini o'chirish va yangilarini qo'shish
  nv := jsonb_set(nv,'{events}',
     (select coalesce(jsonb_agg(v),'[]'::jsonb) from jsonb_array_elements(coalesce(nv->'events','[]'::jsonb)) v
       where not (v->>'type'='groupmsg' and v->>'actor'=me_name and myg ? (v->>'group') and not exists(select 1 from jsonb_array_elements(coalesce(p_data->'events','[]'::jsonb)) y where y->>'id'=v->>'id')))
   || (select coalesce(jsonb_agg(y),'[]'::jsonb) from jsonb_array_elements(coalesce(p_data->'events','[]'::jsonb)) y
       where y->>'actor'=me_name and (y->>'personId' is null or y->>'personId'='' or y->>'personId'=pid) and (myg ? (y->>'group'))
         and not exists(select 1 from jsonb_array_elements(coalesce(dk->'events','[]'::jsonb)) v where v->>'id'=y->>'id')));
 else
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 if nv is distinct from cur then
  update app_private.app_state_store set data=nv, version=version+1, updated_at=now(), updated_by=(select auth.uid()) where key=p_key returning version into ver;
 else select version into ver from app_private.app_state_store where key=p_key; end if;
 return ver;
end $function$;

create or replace function app_private.student_state_k(p_known jsonb) returns jsonb
language plpgsql stable security definer set search_path to '' as $function$
declare pid text := app_private.student_pid(); dk jsonb; myg jsonb; mates jsonb; out jsonb := '{}'::jsonb; r record; x0 jsonb; d jsonb; me_name text;
begin
 if pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 for r in select key, version from app_private.app_state_store
   where key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionWordTestV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionSpeakAudioV1','newActionContentV1','newActionHolidaysV1')
      or key like 'newActionDemo%' loop
  if coalesce((p_known->>r.key)::bigint,-1) = r.version then out := out || jsonb_build_object(r.key,jsonb_build_object('version',r.version,'same',true)); continue; end if;
  if dk is null and r.key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1') then
   select data into dk from app_private.app_state_store where key='newActionDirectorSharedV1';
   select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=pid;
   select coalesce(jsonb_agg(distinct e->>'personId'),'[]'::jsonb) into mates from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where myg ? (e->>'group');
   select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=pid;
  end if;
  if r.key='newActionDirectorSharedV1' then x0 := dk; else select data into x0 from app_private.app_state_store where key=r.key; end if;
  d := null;
  if r.key='newActionDirectorSharedV1' then
   d := (x0 - 'people' - 'enrollments' - 'events' - 'marketingShares')
    || jsonb_build_object(
     'people',(select coalesce(jsonb_agg(case when x->>'id'=pid then x else jsonb_build_object('id',x->'id','name',x->'name','photo',x->'photo') end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'people','[]'::jsonb)) x where mates ? (x->>'id') or x->>'id'=pid),
     'enrollments',(select coalesce(jsonb_agg(case when e->>'personId'=pid then e else e - 'balance' - 'payPromise' - 'payPromiseBy' - 'discount' end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'enrollments','[]'::jsonb)) e where myg ? (e->>'group') or e->>'personId'=pid),
     'events',(select coalesce(jsonb_agg(v),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'events','[]'::jsonb)) v where (v->>'personId' is null or v->>'personId'='' or v->>'personId'=pid) and (myg ? (v->>'group') or v->>'personId'=pid)));
  elsif r.key='newActionStudentAppV1' then
   d := (x0 - 'u') || jsonb_build_object('u',(select coalesce(jsonb_object_agg(k, case when k=pid then v else jsonb_build_object('attempts',(select coalesce(jsonb_agg(jsonb_build_object('group',a->'group','mod',a->'mod','sec',a->'sec','score',a->'score','first',a->'first')),'[]'::jsonb) from jsonb_array_elements(coalesce(v->'attempts','[]'::jsonb)) a)) end),'{}'::jsonb) from jsonb_each(coalesce(x0->'u','{}'::jsonb)) as t(k,v) where k=pid or mates ? k));
  elsif r.key='newActionKidsV1' then
   d := (x0 - 'grades' - 'daily') || jsonb_build_object(
     'grades',(select coalesce(jsonb_agg(g),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'grades','[]'::jsonb)) g where myg ? (g->>'group')),
     'daily',(select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(x0->'daily','{}'::jsonb)) as t(k,v) where k=pid or mates ? k));
  elsif r.key='newActionStudentLedgerV1' then
   d := jsonb_build_object('at',x0->'at','by',jsonb_strip_nulls(jsonb_build_object(pid,x0->'by'->pid)));
  elsif r.key='newActionLedgerEditsV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like '%|'||pid||'|%');
  elsif r.key in ('newActionWordTestV1') then
   d := (x0 - 'u') || jsonb_build_object('u',jsonb_strip_nulls(jsonb_build_object(pid,x0->'u'->pid)));
  elsif r.key='newActionStudentWorksV1' then
   d := (x0 - 'items') || jsonb_build_object('items',(select coalesce(jsonb_agg(w),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'items','[]'::jsonb)) w where w->>'studentId'=pid));
  elsif r.key='newActionStudentOutcomesV1' then
   d := jsonb_build_object('finalExams',(select coalesce(jsonb_agg(f),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'finalExams','[]'::jsonb)) f where f->>'studentId'=pid or f->>'student'=me_name));
  elsif r.key='newActionSpeakAudioV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like pid||'|%');
  else d := x0;
  end if;
  if d is not null then out := out || jsonb_build_object(r.key, jsonb_build_object('data',d,'version',r.version)); end if;
 end loop;
 return jsonb_build_object('pid',pid,'keys',out);
end $function$;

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

drop function if exists public.ds_put(bigint,jsonb,jsonb,jsonb), public.ds_pull(bigint,bigint,numeric), app_private.ds_ev(jsonb,jsonb), app_private.st_ds_split(), app_private.ds_full(jsonb);
drop table app_private.ds_events;
alter table app_private.app_state_store drop column if exists core_version;
commit;
