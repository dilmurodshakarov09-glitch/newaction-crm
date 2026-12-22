-- ============================================================================
-- Multilevel Turbo (Dilmurod, 2026-12-21): har kuni dars, Beginner → Intermediate.
--  1) Ustoz guruhga Ingliz tili darajasini (`level`: Beginner/Elementary/Pre-Intermediate/Intermediate) yoza oladi —
--     app_private.st_ds_merge_teacher ruxsat etilgan maydonlariga 'level' qo'shildi (qolgani o'zgarmagan).
--  2) Umumiy reyting (app_private.rating_rows → public.rating_board): kursi «Multilevel Turbo» bo'lgan ingliz guruhida
--     oylik ball (birinchi urinishlar + final exam) 2 ga bo'linadi (35 dan 30 → 15). Skill/modul natijalari o'zgarmaydi.
--  Brauzerdagi nusxalar: student.html ptsFirst (NaStu.rf), teacher.html tLocalPts (NaStu.rf) — qoida bir xil bo'lishi shart.
--  Qaytarish: 2026-12-turbo.rollback.sql
-- ============================================================================
CREATE OR REPLACE FUNCTION app_private.st_ds_merge_teacher(db jsonb, cl jsonb, t text, tid text)
 RETURNS jsonb LANGUAGE plpgsql IMMUTABLE SET search_path TO ''
AS $function$
declare tg text[]; g jsonb; e jsonb; v jsonb;
begin
 db := coalesce(db,'{}');
 select coalesce(array_agg(x->>'name'),'{}') into tg from jsonb_array_elements(coalesce(db->'groups','[]')) x
  where (coalesce(t,'')<>'' and lower(btrim(coalesce(x->>'teacher','')))=t)
     or (coalesce(tid,'')<>'' and coalesce(x->>'teacherId','')=tid);
 g := app_private.st_merge(db->'groups', cl->'groups',
   (select coalesce(array_agg(x->>'name' = any(tg) order by o),'{}') from jsonb_array_elements(coalesce(db->'groups','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(x->>'name' = any(tg) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'groups')='array' then cl->'groups' else '[]' end) with ordinality t(x,o)),
   false, false, array['course','module','part','skills','exams','klevel','kmod','book','level'], 'name');
 e := app_private.st_merge(db->'enrollments', cl->'enrollments',
   (select coalesce(array_agg(x->>'group' = any(tg) order by o),'{}') from jsonb_array_elements(coalesce(db->'enrollments','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(x->>'group' = any(tg) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'enrollments')='array' then cl->'enrollments' else '[]' end) with ordinality t(x,o)),
   false, false, array['marks','points']);
 v := app_private.st_merge(db->'events', cl->'events',
   (select coalesce(array_agg(x->>'group' = any(tg) order by o),'{}') from jsonb_array_elements(coalesce(db->'events','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(x->>'group' = any(tg) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'events')='array' then cl->'events' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 return db || jsonb_build_object('groups',g,'enrollments',e,'events',v);
end $function$;

create or replace function app_private.rating_rows(p_month text)
returns table(pid text, name text, grp text, branch text, teacher text, direction text, pts numeric)
language sql stable security definer set search_path to '' as $$
 with d as (select data from app_private.app_state_store where key='newActionDirectorSharedV1'),
 g as (select x->>'name' gname, coalesce(x->>'branch','') br, coalesce(x->>'teacher','') tch, coalesce(nullif(x->>'direction',''),'Ingliz tili') dir,
              lower(btrim(coalesce(x->>'course',''))) ~ '^multilevel\s*turbo' turbo
        from d, jsonb_array_elements(coalesce(d.data->'groups','[]')) x where coalesce(x->>'status','') not in ('Arxiv','Yakunlangan')),
 e as (select distinct x->>'personId' pid, x->>'group' gname from d, jsonb_array_elements(coalesce(d.data->'enrollments','[]')) x
        where coalesce(x->>'status','') not in ('Arxiv','Bitirdi','Ko‘chirildi') and coalesce(x->>'personId','')<>''),
 p as (select x->>'id' pid, coalesce(x->>'name','—') nm from d, jsonb_array_elements(coalesce(d.data->'people','[]')) x),
 w as (select x->>'id' id, x->>'score' sc from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'items','[]')) x
        where s.key='newActionStudentWorksV1' and coalesce(x->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$'),
 att as (select u.key pid, a from app_private.app_state_store s, jsonb_each(coalesce(s.data->'u','{}')) u, jsonb_array_elements(coalesce(u.value->'attempts','[]')) a
        where s.key='newActionStudentAppV1' and coalesce(a->>'first','')='true' and a->>'month'=p_month),
 eng as (select att.pid, att.a->>'group' gname,
          sum(case when w.sc is not null then least(coalesce(nullif(att.a->>'max','')::numeric,10), w.sc::numeric)
                   when coalesce(att.a->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$' then (att.a->>'score')::numeric else 0 end) s
         from att left join w on w.id=att.a->>'workId' group by 1,2),
 fin as (select coalesce(x->>'studentId','') pid, sum(case when coalesce(x->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$' then (x->>'score')::numeric else 0 end) s
         from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'finalExams')='array' then s.data->'finalExams' else '[]' end) x
         where s.key='newActionStudentOutcomesV1'
           and coalesce(nullif(x->>'month',''), to_char(now() at time zone 'Asia/Tashkent','YYYY-MM'))=p_month group by 1),
 kd as (select dl.key pid, sum(case when coalesce(v.value#>>'{}','') ~ '^-?[0-9]+(\.[0-9]+)?$' then (v.value#>>'{}')::numeric else 0 end) s
        from app_private.app_state_store s, jsonb_each(case when jsonb_typeof(s.data->'daily')='object' then s.data->'daily' else '{}' end) dl,
             jsonb_each(case when jsonb_typeof(dl.value)='object' then dl.value else '{}' end) v
        where s.key='newActionKidsV1' and v.key like p_month||'-%' group by 1)
 select e.pid, coalesce(p.nm,'—'), g.gname, g.br, g.tch, g.dir,
   case when g.dir in ('Kids','Rus tili','Turk tili') then coalesce(kd.s,0)
        when g.turbo and g.dir='Ingliz tili' then (coalesce(eng.s,0)+coalesce(fin.s,0))*0.5
        else coalesce(eng.s,0)+coalesce(fin.s,0) end
 from e join g on g.gname=e.gname
 left join p on p.pid=e.pid
 left join eng on eng.pid=e.pid and eng.gname=e.gname
 left join fin on fin.pid=e.pid
 left join kd on kd.pid=e.pid
$$;
revoke all on function app_private.rating_rows(text) from public, anon, authenticated;
