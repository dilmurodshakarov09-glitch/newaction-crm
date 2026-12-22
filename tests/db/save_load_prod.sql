-- Production'dagi (2026-12-22) o'quvchi funksiyalari, test muhiti uchun
CREATE OR REPLACE FUNCTION app_private.d9(t text) RETURNS text LANGUAGE sql IMMUTABLE SET search_path TO '' AS $function$ select right(regexp_replace(coalesce(t,''),'\D','','g'),9) $function$;
CREATE OR REPLACE FUNCTION app_private.student_pid()
 RETURNS text
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
 select x->>'id' from app_private.app_state_store s cross join lateral jsonb_array_elements(coalesce(s.data->'people','[]'::jsonb)) x
 where s.key='newActionDirectorSharedV1' and app_private.current_role()='student'
   and app_private.d9(x->>'phone')=app_private.d9((select phone from public.profiles where id=(select auth.uid())))
   and length(app_private.d9(x->>'phone'))=9 limit 1 $function$;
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
