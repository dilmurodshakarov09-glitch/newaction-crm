-- 2026-12-save-load.sql ni qaytarish: funksiyalarning 2026-12-22 dagi production matni (md5 tekshirilgan: tests/db/save_load_test.py)
begin;
CREATE OR REPLACE FUNCTION app_private.st_ds_merge_branch(db jsonb, cl jsonb, b text, reals jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare sc jsonb; g jsonb; e jsonb; p jsonb; v jsonb; vg_new text[]; hg text[]; allg text[]; dbe text[]; dbv text[];
begin
 db := coalesce(db,'{}'); sc := app_private.st_ds_scope(db,b,reals);
 select array(select jsonb_array_elements_text(sc->'hg')) into hg;
 g := app_private.st_brarr_merge(db->'groups', cl->'groups', b, reals, false, 'name');
 select coalesce(array_agg(x->>'name'),'{}') into vg_new from jsonb_array_elements(g) x where app_private.st_brvis(x,b,reals);
 select coalesce(array_agg(x->>'name'),'{}') into allg from jsonb_array_elements(g) x;
 select coalesce(array_agg(x->>'id'),'{}') into dbe from jsonb_array_elements(coalesce(db->'enrollments','[]')) x where x->>'id' is not null;
 e := app_private.st_merge(db->'enrollments', cl->'enrollments',
   (select coalesce(array_agg((sc->'ve') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'enrollments','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(case when x->>'id' = any(dbe) then x->>'group' = any(vg_new) else x->>'group' = any(allg) end order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'enrollments')='array' then cl->'enrollments' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 e := (select coalesce(jsonb_agg(case when not (x->>'id' = any(dbe)) and not (x->>'group' = any(vg_new))
          then (x - array['payPromise','payPromiseBy','discount','discountNote','payments']) || '{"balance":0}' else x end order by o),'[]')
       from jsonb_array_elements(e) with ordinality t(x,o));
 p := app_private.st_merge(db->'people', cl->'people',
   (select coalesce(array_agg((sc->'vp') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(true),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'people')='array' then cl->'people' else '[]' end)),
   true, true, null);
 p := p || coalesce((select jsonb_agg(x) from jsonb_array_elements(coalesce(db->'people','[]')) x
   where not exists(select 1 from jsonb_array_elements(p) y where y->>'id'=x->>'id')
     and exists(select 1 from jsonb_array_elements(e) z where z->>'personId'=x->>'id')),'[]');
 p := (select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
   from jsonb_array_elements(p) with ordinality t(x,o)
   left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'people','[]')) y where y->>'id'=x->>'id' limit 1) d on true);
 select coalesce(array_agg(x->>'id'),'{}') into dbv from jsonb_array_elements(coalesce(db->'events','[]')) x where x->>'id' is not null;
 v := app_private.st_merge(db->'events', cl->'events',
   (select coalesce(array_agg(app_private.st_ev_vis(x,b,reals,sc) order by o),'{}') from jsonb_array_elements(coalesce(db->'events','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(not (x->>'id' = any(dbv)) or not ((coalesce(x->>'branch','')<>'' and (reals ? lower(btrim(x->>'branch'))) and lower(btrim(x->>'branch'))<>b) or (coalesce(x->>'group','')<>'' and x->>'group' = any(hg))) order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'events')='array' then cl->'events' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 return db || (coalesce(cl,'{}') - 'groups' - 'enrollments' - 'people' - 'events')
   || jsonb_build_object('groups',g,'enrollments',e,'people',p,'events',v);
end $function$;
CREATE OR REPLACE FUNCTION app_private.st_ds_scope(ds jsonb, b text, reals jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare vg text[]; hg text[]; ve text[]; vp text[]; ep text[]; ea text[];
begin
 select coalesce(array_agg(g->>'name') filter (where app_private.st_brvis(g,b,reals)),'{}'),
        coalesce(array_agg(g->>'name') filter (where not app_private.st_brvis(g,b,reals)),'{}')
   into vg, hg from jsonb_array_elements(coalesce(ds->'groups','[]')) g;
 select coalesce(array_agg(e->>'id'),'{}') into ve from jsonb_array_elements(coalesce(ds->'enrollments','[]')) e where e->>'group' = any(vg);
 select coalesce(array_agg(e->>'personId') filter (where e->>'group' = any(vg)),'{}'), coalesce(array_agg(e->>'personId'),'{}') into ep, ea
   from jsonb_array_elements(coalesce(ds->'enrollments','[]')) e;
 select coalesce(array_agg(p->>'id'),'{}') into vp from jsonb_array_elements(coalesce(ds->'people','[]')) p
  where p->>'id' = any(ep) or not (p->>'id' = any(ea));
 return jsonb_build_object('vg',to_jsonb(vg),'hg',to_jsonb(hg),'ve',to_jsonb(ve),'vp',to_jsonb(vp));
end $function$;
CREATE OR REPLACE FUNCTION app_private.st_ds_view(ds jsonb, b text, reals jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare sc jsonb := app_private.st_ds_scope(ds,b,reals);
begin
 return ds || jsonb_build_object(
  'groups',coalesce(ds->'groups','[]'),
  'enrollments',(select coalesce(jsonb_agg(case when (sc->'ve') ? (e->>'id') then e else e - array['balance','payPromise','payPromiseBy','discount','discountNote','payments'] end order by o),'[]')
     from jsonb_array_elements(coalesce(ds->'enrollments','[]')) with ordinality t(e,o)),
  'people',(select coalesce(jsonb_agg(case when (sc->'vp') ? (p->>'id') then p else p - 'pin' end order by o),'[]') from jsonb_array_elements(coalesce(ds->'people','[]')) with ordinality t(p,o)),
  'events',(select coalesce(jsonb_agg(v order by o),'[]') from jsonb_array_elements(coalesce(ds->'events','[]')) with ordinality t(v,o) where app_private.st_ev_vis(v,b,reals,sc)));
end $function$;
CREATE OR REPLACE FUNCTION public.state_put(p_key text, p_data jsonb, p_version bigint)
 RETURNS bigint
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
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
 update app_private.app_state_store set data=nd, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;
CREATE OR REPLACE FUNCTION public.student_state()
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare pid text := app_private.student_pid(); dk jsonb; myg jsonb; mates jsonb; out jsonb := '{}'::jsonb; r record; d jsonb; me_name text;
begin
 if pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 select data into dk from app_private.app_state_store where key='newActionDirectorSharedV1';
 select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=pid;
 select coalesce(jsonb_agg(distinct e->>'personId'),'[]'::jsonb) into mates from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where myg ? (e->>'group');
 select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=pid;
 for r in select key, data, version from app_private.app_state_store loop
  d := null;
  if r.key='newActionDirectorSharedV1' then
   d := (r.data - 'people' - 'enrollments' - 'events' - 'marketingShares')
    || jsonb_build_object(
     'people',(select coalesce(jsonb_agg(case when x->>'id'=pid then x else jsonb_build_object('id',x->'id','name',x->'name','photo',x->'photo') end),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'people','[]'::jsonb)) x where mates ? (x->>'id') or x->>'id'=pid),
     'enrollments',(select coalesce(jsonb_agg(case when e->>'personId'=pid then e else e - 'balance' - 'payPromise' - 'payPromiseBy' - 'discount' end),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'enrollments','[]'::jsonb)) e where myg ? (e->>'group') or e->>'personId'=pid),
     'events',(select coalesce(jsonb_agg(v),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'events','[]'::jsonb)) v where (v->>'personId' is null or v->>'personId'='' or v->>'personId'=pid) and (myg ? (v->>'group') or v->>'personId'=pid)));
  elsif r.key='newActionStudentAppV1' then
   d := (r.data - 'u') || jsonb_build_object('u',(select coalesce(jsonb_object_agg(k, case when k=pid then v else jsonb_build_object('attempts',(select coalesce(jsonb_agg(jsonb_build_object('group',a->'group','mod',a->'mod','sec',a->'sec','score',a->'score','first',a->'first')),'[]'::jsonb) from jsonb_array_elements(coalesce(v->'attempts','[]'::jsonb)) a)) end),'{}'::jsonb) from jsonb_each(coalesce(r.data->'u','{}'::jsonb)) as t(k,v) where k=pid or mates ? k));
  elsif r.key='newActionKidsV1' then
   d := (r.data - 'grades' - 'daily') || jsonb_build_object(
     'grades',(select coalesce(jsonb_agg(g),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'grades','[]'::jsonb)) g where myg ? (g->>'group')),
     'daily',(select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(r.data->'daily','{}'::jsonb)) as t(k,v) where k=pid or mates ? k));
  elsif r.key='newActionStudentLedgerV1' then
   d := jsonb_build_object('at',r.data->'at','by',jsonb_strip_nulls(jsonb_build_object(pid,r.data->'by'->pid)));
  elsif r.key='newActionLedgerEditsV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(r.data) as t(k,v) where k like '%|'||pid||'|%');
  elsif r.key in ('newActionWordTestV1') then
   d := (r.data - 'u') || jsonb_build_object('u',jsonb_strip_nulls(jsonb_build_object(pid,r.data->'u'->pid)));
  elsif r.key='newActionStudentWorksV1' then
   d := (r.data - 'items') || jsonb_build_object('items',(select coalesce(jsonb_agg(w),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'items','[]'::jsonb)) w where w->>'studentId'=pid));
  elsif r.key='newActionStudentOutcomesV1' then
   d := jsonb_build_object('finalExams',(select coalesce(jsonb_agg(f),'[]'::jsonb) from jsonb_array_elements(coalesce(r.data->'finalExams','[]'::jsonb)) f where f->>'studentId'=pid or f->>'student'=me_name));
  elsif r.key='newActionSpeakAudioV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(r.data) as t(k,v) where k like pid||'|%');
  elsif r.key in ('newActionContentV1','newActionHolidaysV1') or r.key like 'newActionDemo%' then
   d := r.data;
  end if;
  if d is not null then out := out || jsonb_build_object(r.key, jsonb_build_object('data',d,'version',r.version)); end if;
 end loop;
 return jsonb_build_object('pid',pid,'keys',out);
end $function$;
CREATE OR REPLACE FUNCTION public.student_state_since(p_known jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare full_s jsonb := public.student_state(); k text; v jsonb; out jsonb := '{}'::jsonb;
begin
 for k, v in select * from jsonb_each(full_s->'keys') loop
  if coalesce((p_known->>k)::bigint,-1) <> (v->>'version')::bigint then out := out || jsonb_build_object(k,v); else out := out || jsonb_build_object(k,jsonb_build_object('version',v->'version','same',true)); end if;
 end loop;
 return jsonb_build_object('pid',full_s->'pid','keys',out);
end $function$;
drop function if exists app_private.student_state_k(jsonb);
drop function if exists app_private.st_idset(jsonb);
drop function if exists app_private.st_fldset(jsonb,text);
commit;
