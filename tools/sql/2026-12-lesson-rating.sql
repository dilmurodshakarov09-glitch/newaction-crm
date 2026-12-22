-- ============================================================================
-- O'quvchi o'zining reyting ballarini ko'radi (Dilmurod, 2026-12-22): student_state_k natijasidagi newActionStudentOutcomesV1 ga examRating
-- qo'shildi — faqat shu o'quvchining yozuvlari. Upper-Intermediate/Multilevel/IELTS ustozi har darsda qo'yadigan 0–35 ball (lesson:true) va
-- imtihon kuni bali shu yerda. rating_rows, state_view, state_merge o'zgarmagan (examRating ularda allaqachon hisobga olingan).
-- Qaytarish: 2026-12-lesson-rating.rollback.sql. Test: python3 tests/db/lesson_rating_test.py
-- ============================================================================
create or replace function app_private.student_state_k(p_known jsonb) returns jsonb
language plpgsql stable security definer set search_path to '' as $function$
declare v_pid text := app_private.student_pid(); dk jsonb; myg jsonb; mates jsonb; out jsonb := '{}'::jsonb; r record; x0 jsonb; d jsonb; me_name text;
begin
 if v_pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 for r in select key, version from app_private.app_state_store
   where key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionWordTestV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionSpeakAudioV1','newActionContentV1','newActionHolidaysV1')
      or key like 'newActionDemo%' loop
  if coalesce((p_known->>r.key)::bigint,-1) = r.version then out := out || jsonb_build_object(r.key,jsonb_build_object('version',r.version,'same',true)); continue; end if;
  if dk is null and r.key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1') then
   select data into dk from app_private.app_state_store where key='newActionDirectorSharedV1';
   select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=v_pid;
   select coalesce(jsonb_agg(distinct e->>'personId'),'[]'::jsonb) into mates from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where myg ? (e->>'group');
   select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=v_pid;
  end if;
  if r.key='newActionDirectorSharedV1' then x0 := dk; else select data into x0 from app_private.app_state_store where key=r.key; end if;
  d := null;
  if r.key='newActionDirectorSharedV1' then
   d := (x0 - 'people' - 'enrollments' - 'events' - 'marketingShares')
    || jsonb_build_object(
     'people',(select coalesce(jsonb_agg(case when x->>'id'=v_pid then x else jsonb_build_object('id',x->'id','name',x->'name','photo',x->'photo') end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'people','[]'::jsonb)) x where mates ? (x->>'id') or x->>'id'=v_pid),
     'enrollments',(select coalesce(jsonb_agg(case when e->>'personId'=v_pid then e else e - 'balance' - 'payPromise' - 'payPromiseBy' - 'discount' end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'enrollments','[]'::jsonb)) e where myg ? (e->>'group') or e->>'personId'=v_pid),
     'events',(select coalesce(jsonb_agg(e.data order by e.ord),'[]'::jsonb) from app_private.ds_events e where not e.del and (e.pid is null or e.pid='' or e.pid=v_pid) and (myg ? e.grp or e.pid=v_pid)));
  elsif r.key='newActionStudentAppV1' then
   d := (x0 - 'u') || jsonb_build_object('u',(select coalesce(jsonb_object_agg(k, case when k=v_pid then v else jsonb_build_object('attempts',(select coalesce(jsonb_agg(jsonb_build_object('group',a->'group','mod',a->'mod','sec',a->'sec','score',a->'score','first',a->'first')),'[]'::jsonb) from jsonb_array_elements(coalesce(v->'attempts','[]'::jsonb)) a)) end),'{}'::jsonb) from jsonb_each(coalesce(x0->'u','{}'::jsonb)) as t(k,v) where k=v_pid or mates ? k));
  elsif r.key='newActionKidsV1' then
   d := (x0 - 'grades' - 'daily') || jsonb_build_object(
     'grades',(select coalesce(jsonb_agg(g),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'grades','[]'::jsonb)) g where myg ? (g->>'group')),
     'daily',(select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(x0->'daily','{}'::jsonb)) as t(k,v) where k=v_pid or mates ? k));
  elsif r.key='newActionStudentLedgerV1' then
   d := jsonb_build_object('at',x0->'at','by',jsonb_strip_nulls(jsonb_build_object(v_pid,x0->'by'->v_pid)));
  elsif r.key='newActionLedgerEditsV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like '%|'||v_pid||'|%');
  elsif r.key in ('newActionWordTestV1') then
   d := (x0 - 'u') || jsonb_build_object('u',jsonb_strip_nulls(jsonb_build_object(v_pid,x0->'u'->v_pid)));
  elsif r.key='newActionStudentWorksV1' then
   d := (x0 - 'items') || jsonb_build_object('items',(select coalesce(jsonb_agg(w),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'items','[]'::jsonb)) w where w->>'studentId'=v_pid));
  elsif r.key='newActionStudentOutcomesV1' then
   d := jsonb_build_object('finalExams',(select coalesce(jsonb_agg(f),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'finalExams','[]'::jsonb)) f where f->>'studentId'=v_pid or f->>'student'=me_name),
    'examRating',(select coalesce(jsonb_agg(f),'[]'::jsonb) from jsonb_array_elements(case when jsonb_typeof(x0->'examRating')='array' then x0->'examRating' else '[]'::jsonb end) f where f->>'studentId'=v_pid));
  elsif r.key='newActionSpeakAudioV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like v_pid||'|%');
  else d := x0;
  end if;
  if d is not null then out := out || jsonb_build_object(r.key, jsonb_build_object('data',d,'version',r.version)); end if;
 end loop;
 return jsonb_build_object('pid',v_pid,'keys',out);
end $function$;
revoke all on function app_private.student_state_k(jsonb) from public, anon, authenticated;
