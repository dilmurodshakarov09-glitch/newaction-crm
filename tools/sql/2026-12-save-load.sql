-- ============================================================================
-- Saqlash yuklamasi (2026-12-22): ma'lumot va huquqlar O'ZGARMAYDI, faqat ortiqcha ish kamayadi.
--  1) state_put: paneldan avtomatik hisoblanadigan nusxalarda (o'quvchi balansi, xodimlar reytingi) mazmun bir xil bo'lib,
--     faqat «at» (vaqt) farq qilsa — yozilmaydi va versiya oshmaydi (21-dekabrda 4 500 yozuvdan 3 400 tasi shular edi).
--  2) st_ds_scope / st_ds_view / st_ds_merge_branch: natija avvalgidek, lekin har hodisa uchun ro'yxat qayta nusxalanmaydi
--     (sekin so'rovlar — statement timeout — deyarli hammasi shu yerda to'xtardi).
--  3) student_state_since: o'zgarmagan bo'limlar umuman yig'ilmaydi (ilgari har 20 s da 3 MB darslar banki ham yig'ilib, tashlab yuborilardi).
-- Qaytarish: 2026-12-save-load.rollback.sql. Test: python3 tests/db/save_load_test.py
-- ============================================================================
begin;

-- id ro'yxati -> {id:true} (obyektda qidirish tez)
create or replace function app_private.st_idset(a jsonb) returns jsonb
language sql immutable set search_path to '' as $$
 select coalesce(jsonb_object_agg(x,true) filter (where x is not null),'{}'::jsonb) from jsonb_array_elements_text(case when jsonb_typeof(a)='array' then a else '[]'::jsonb end) x $$;
create or replace function app_private.st_fldset(a jsonb, f text) returns jsonb
language sql immutable set search_path to '' as $$
 select coalesce(jsonb_object_agg(x->>f,true) filter (where x->>f is not null),'{}'::jsonb) from jsonb_array_elements(case when jsonb_typeof(a)='array' then a else '[]'::jsonb end) x $$;

create or replace function app_private.st_ds_scope(ds jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare vg jsonb; hg jsonb; ve jsonb; vp jsonb; vgs jsonb; ep jsonb; ea jsonb;
begin
 select coalesce(jsonb_agg(g->>'name' order by o) filter (where vis),'[]'), coalesce(jsonb_agg(g->>'name' order by o) filter (where not vis),'[]') into vg, hg
   from (select g, o, app_private.st_brvis(g,b,reals) vis from jsonb_array_elements(coalesce(ds->'groups','[]')) with ordinality t(g,o)) q;
 vgs := app_private.st_idset(vg);
 select coalesce(jsonb_agg(e->>'id' order by o) filter (where vis),'[]'), coalesce(jsonb_object_agg(e->>'personId',true) filter (where vis and e->>'personId' is not null),'{}'),
        coalesce(jsonb_object_agg(e->>'personId',true) filter (where e->>'personId' is not null),'{}') into ve, ep, ea
   from (select e, o, coalesce(vgs ? (e->>'group'),false) vis from jsonb_array_elements(coalesce(ds->'enrollments','[]')) with ordinality t(e,o)) q;
 select coalesce(jsonb_agg(p->>'id' order by o),'[]') into vp from jsonb_array_elements(coalesce(ds->'people','[]')) with ordinality t(p,o)
  where ep ? (p->>'id') or not (ea ? (p->>'id'));
 return jsonb_build_object('vg',vg,'hg',hg,'ve',ve,'vp',vp);
end $$;

create or replace function app_private.st_ds_view(ds jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare sc jsonb := app_private.st_ds_scope(ds,b,reals); vg jsonb := app_private.st_idset(sc->'vg'); hg jsonb := app_private.st_idset(sc->'hg'); ve jsonb := app_private.st_idset(sc->'ve'); vp jsonb := app_private.st_idset(sc->'vp');
begin
 return ds || jsonb_build_object(
  -- guruhlar va o'quvchilar hammasi ko'rinadi; boshqa filialda balans/chegirma va PIN yashiriladi
  'groups',coalesce(ds->'groups','[]'),
  'enrollments',(select coalesce(jsonb_agg(case when ve ? (e->>'id') then e else e - array['balance','payPromise','payPromiseBy','discount','discountNote','payments'] end order by o),'[]')
     from jsonb_array_elements(coalesce(ds->'enrollments','[]')) with ordinality t(e,o)),
  'people',(select coalesce(jsonb_agg(case when vp ? (p->>'id') then p else p - 'pin' end order by o),'[]') from jsonb_array_elements(coalesce(ds->'people','[]')) with ordinality t(p,o)),
  -- qoida: app_private.st_ev_vis bilan bir xil
  'events',(select coalesce(jsonb_agg(v order by o),'[]') from (select v, o, coalesce(v->>'branch','') br, lower(btrim(v->>'branch')) lb, coalesce(v->>'group','') g, coalesce(v->>'enrollmentId','') ei, coalesce(v->>'personId','') pi
      from jsonb_array_elements(coalesce(ds->'events','[]')) with ordinality t(v,o)) q
     where case when br<>'' and reals ? lb then lb=b when g<>'' and hg ? g then false when g<>'' and vg ? g then true when ei<>'' then ve ? ei when pi<>'' then vp ? pi else true end));
end $$;

create or replace function app_private.st_ds_merge_branch(db jsonb, cl jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare sc jsonb; g jsonb; e jsonb; p jsonb; v jsonb; vg_new jsonb; allg jsonb; dbe jsonb; dbv jsonb; vg jsonb; hg jsonb; ve jsonb; vp jsonb; pm jsonb; ps jsonb; es jsonb;
begin
 db := coalesce(db,'{}'); sc := app_private.st_ds_scope(db,b,reals);
 vg := app_private.st_idset(sc->'vg'); hg := app_private.st_idset(sc->'hg'); ve := app_private.st_idset(sc->'ve'); vp := app_private.st_idset(sc->'vp');
 -- guruhlar: faqat o'z filiali; boshqa filialga o'tkazib bo'lmaydi
 g := app_private.st_brarr_merge(db->'groups', cl->'groups', b, reals, false, 'name');
 select coalesce(jsonb_object_agg(x->>'name',true) filter (where app_private.st_brvis(x,b,reals)),'{}'), coalesce(jsonb_object_agg(x->>'name',true),'{}') into vg_new, allg
   from jsonb_array_elements(g) x where x->>'name' is not null;
 dbe := app_private.st_fldset(db->'enrollments','id');
 -- yozilishlar: o'z filialida to'liq; boshqa filial guruhiga faqat YANGI yozilish (balanssiz)
 e := app_private.st_merge(db->'enrollments', cl->'enrollments',
   (select coalesce(array_agg(ve ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'enrollments','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(case when dbe ? (x->>'id') then vg_new ? (x->>'group') else allg ? (x->>'group') end order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'enrollments')='array' then cl->'enrollments' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 e := (select coalesce(jsonb_agg(case when not (dbe ? (x->>'id')) and not (vg_new ? (x->>'group'))
          then (x - array['payPromise','payPromiseBy','discount','discountNote','payments']) || '{"balance":0}' else x end order by o),'[]')
       from jsonb_array_elements(e) with ordinality t(x,o));
 -- odamlar: ko'rinadiganlar o'zgaradi; boshqa filialdagi odamni ko'ra/o'zgartira olmaydi
 p := app_private.st_merge(db->'people', cl->'people',
   (select coalesce(array_agg(vp ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(true),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'people')='array' then cl->'people' else '[]' end)),
   true, true, null);
 -- boshqa filialda hali yozilishi bor odam o'chirilmaydi
 ps := app_private.st_fldset(p,'id'); es := app_private.st_fldset(e,'personId');
 p := p || coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(x,o) where not (ps ? (x->>'id')) and es ? (x->>'id')),'[]');
 -- PIN mijozda bo'lmasa, DB dagisi saqlanadi
 select coalesce(jsonb_object_agg(id,pin) filter (where pin is not null),'{}') into pm from (select distinct on (y->>'id') y->>'id' id, y->'pin' pin
   from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(y,o) where y->>'id' is not null order by y->>'id', o) z;
 p := (select coalesce(jsonb_agg(case when not (x ? 'pin') and pm ? (x->>'id') then x || jsonb_build_object('pin',pm->(x->>'id')) else x end order by o),'[]') from jsonb_array_elements(p) with ordinality t(x,o));
 -- hodisalar: o'z doirasida to'liq; boshqa filial uchun faqat yangi hodisa (ko'rinish qoidasi: st_ev_vis bilan bir xil)
 dbv := app_private.st_fldset(db->'events','id');
 v := app_private.st_merge(db->'events', cl->'events',
   (select coalesce(array_agg(case when br<>'' and reals ? lb then lb=b when g0<>'' and hg ? g0 then false when g0<>'' and vg ? g0 then true when ei<>'' then ve ? ei when pi<>'' then vp ? pi else true end order by o),'{}')
      from (select o, coalesce(x->>'branch','') br, lower(btrim(x->>'branch')) lb, coalesce(x->>'group','') g0, coalesce(x->>'enrollmentId','') ei, coalesce(x->>'personId','') pi
        from jsonb_array_elements(coalesce(db->'events','[]')) with ordinality t(x,o)) q),
   (select coalesce(array_agg(not (dbv ? (x->>'id')) or not ((coalesce(x->>'branch','')<>'' and (reals ? lower(btrim(x->>'branch'))) and lower(btrim(x->>'branch'))<>b) or (coalesce(x->>'group','')<>'' and hg ? (x->>'group'))) order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'events')='array' then cl->'events' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 return db || (coalesce(cl,'{}') - 'groups' - 'enrollments' - 'people' - 'events')
   || jsonb_build_object('groups',g,'enrollments',e,'people',p,'events',v);
end $$;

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

-- O'quvchi holati: p_known = {kalit: versiya}; versiyasi bir xil kalit yig'ilmaydi ({version, same:true})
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
create or replace function public.student_state() returns jsonb
language sql stable security definer set search_path to '' as $function$ select app_private.student_state_k('{}'::jsonb) $function$;
create or replace function public.student_state_since(p_known jsonb) returns jsonb
language sql stable security definer set search_path to '' as $function$ select app_private.student_state_k(coalesce(p_known,'{}'::jsonb)) $function$;

revoke all on function app_private.st_idset(jsonb), app_private.st_fldset(jsonb,text), app_private.student_state_k(jsonb) from public, anon, authenticated;
commit;
