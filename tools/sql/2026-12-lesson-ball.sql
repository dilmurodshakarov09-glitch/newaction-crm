-- 10 ballik «Ball» tizimi (Dilmurod, 2026-12-28), 2027-01 oyidan. Oldingi oylar hisobi o'zgarmaydi. Ma'lumotga tegmaydi.
-- Beginner..Intermediate (Turbo, daraja bo'yicha Individual ham): modul qismi (a/b, c/d) bo'yicha birinchi urinishlar yig'indisi (35 dan) -> 1..10 (ball10);
-- Grammar'i yo'q 6 ta c/d qismida (Beginner 7,9; Elementary 1,3,4,11) 30 dan 35 ga moslanadi, 10 ballik Listening 5 ga. Boshqa guruhlar: ustozning
-- darslik bali 0..10. Turbo /2. Brauzer nusxasi: lesson-ball.js (NABall) — QOIDA BIR XIL. Test: python3 tests/rating/lesson_ball_test.py
create or replace function app_private.ball10(n numeric) returns numeric language sql immutable set search_path to '' as $$
 select case when round(n,3)>=33 then 10 when round(n,3)>=30 then 9 when round(n,3)>=27 then 8 when round(n,3)>=24 then 7 when round(n,3)>=21 then 6
  when round(n,3)>=18 then 5 when round(n,3)>=15 then 4 when round(n,3)>=12 then 3 when round(n,3)>=8 then 2 when round(n,3)>=1 then 1 else 0 end::numeric $$;
revoke all on function app_private.ball10(numeric) from public, anon, authenticated;
create or replace function app_private.rating_rows(p_month text)
returns table(pid text, name text, grp text, branch text, teacher text, direction text, pts numeric)
language sql stable security definer set search_path to '' as $$
 with d as (select data from app_private.app_state_store where key='newActionDirectorSharedV1'),
 g as (select x->>'name' gname, coalesce(x->>'branch','') br, coalesce(x->>'teacher','') tch, coalesce(nullif(x->>'direction',''),'Ingliz tili') dir,
              lower(btrim(coalesce(x->>'course',''))) ~ '^multilevel\s*turbo' turbo,
              lower(btrim(coalesce(x->>'course',''))) ~ '^(multilevel\s*turbo|individual\y)' haslv,
              case when lower(btrim(coalesce(x->>'course',''))) ~ '^beginner' then 0 when lower(btrim(coalesce(x->>'course',''))) ~ '^elementary' then 1 else 9 end blv
        from d, jsonb_array_elements(coalesce(d.data->'groups','[]')) x where coalesce(x->>'status','') not in ('Arxiv','Yakunlangan')),
 e as (select distinct x->>'personId' pid, x->>'group' gname from d, jsonb_array_elements(coalesce(d.data->'enrollments','[]')) x
        where coalesce(x->>'status','') not in ('Arxiv','Bitirdi','Ko‘chirildi') and coalesce(x->>'personId','')<>''),
 p as (select x->>'id' pid, coalesce(x->>'name','—') nm from d, jsonb_array_elements(coalesce(d.data->'people','[]')) x),
 w as (select x->>'id' id, x->>'score' sc from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'items','[]')) x
        where s.key='newActionStudentWorksV1' and coalesce(x->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$'),
 att as (select u.key pid, a from app_private.app_state_store s, jsonb_each(coalesce(s.data->'u','{}')) u, jsonb_array_elements(coalesce(u.value->'attempts','[]')) a
        where s.key='newActionStudentAppV1' and coalesce(a->>'first','')='true' and a->>'month'=p_month and p_month<'2027-01'),
 eng as (select att.pid, att.a->>'group' gname,
          sum(case when w.sc is not null then least(coalesce(nullif(att.a->>'max','')::numeric,10), w.sc::numeric)
                   when coalesce(att.a->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$' then (att.a->>'score')::numeric else 0 end) s
         from att left join w on w.id=att.a->>'workId' group by 1,2),
 /* 2027-01 dan: har qism (a/b, c/d) yig'indisi 35 dan -> 1..10. Shu oyda qo'shilgan bal = T(oy oxirigacha) - T(oy boshigacha) */
 b0 as (select u.key pid, a->>'group' gname, a->>'month' mon, a->>'mod' md, regexp_match(coalesce(a->>'sec',''),'^(Grammar|Exercises|Speaking|Listening|Reading|Writing)( ([12]))?$') sm,
          case when coalesce(a->>'lv','') ~ '^[0-9]+$' then (a->>'lv')::int else 0 end alv,
          case when coalesce(a->>'max','') ~ '^[0-9]+(\.[0-9]+)?$' and (a->>'max')::numeric>0 then (a->>'max')::numeric end mx,
          case when w.sc is not null then w.sc::numeric when coalesce(a->>'score','') ~ '^-?[0-9]+(\.[0-9]+)?$' then (a->>'score')::numeric else 0 end sc
        from app_private.app_state_store s, jsonb_each(coalesce(s.data->'u','{}')) u, jsonb_array_elements(coalesce(u.value->'attempts','[]')) a
        left join w on w.id=a->>'workId'
        where p_month>='2027-01' and s.key='newActionStudentAppV1' and coalesce(a->>'first','')='true' and a->>'month'<=p_month),
 b1 as (select b0.pid, b0.gname, b0.mon, b0.md, case when g.haslv then b0.alv else g.blv end lv, coalesce(b0.sm[3],'1') part, b0.sc, b0.mx,
          case when b0.sm[1]='Exercises' then 10::numeric else 5::numeric end std from b0 join g on g.gname=b0.gname where b0.sm is not null),
 b2 as (select pid, gname, mon, md, lv, part, greatest(0,least(coalesce(mx,std),sc))*std/coalesce(mx,std)
          *(case when part='2' and ((lv=0 and md in ('7','9')) or (lv=1 and md in ('1','3','4','11'))) then 35::numeric/30 else 1 end) s from b1),
 b3 as (select pid, gname, sum(s) s1, coalesce(sum(s) filter (where mon<p_month),0) s0 from b2 group by pid, gname, lv, md, part),
 ball as (select pid, gname, sum(app_private.ball10(s1)-app_private.ball10(s0)) s from b3 group by 1,2),
 fin as (select coalesce(x->>'studentId','') pid, coalesce(x->>'group','') gname, sum(least(case when p_month>='2027-01' then 10 else 35 end::numeric, (x->>'pts')::numeric)) s
         from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'examRating')='array' then s.data->'examRating' else '[]' end) x
         where s.key='newActionStudentOutcomesV1' and coalesce(x->>'pts','') ~ '^[0-9]+(\.[0-9]+)?$'
           and left(coalesce(x->>'date',''),7)=p_month group by 1,2),
 kd as (select dl.key pid, sum(case when coalesce(v.value#>>'{}','') ~ '^-?[0-9]+(\.[0-9]+)?$' then least(case when p_month>='2027-01' then 10::numeric end, (v.value#>>'{}')::numeric) else 0 end) s
        from app_private.app_state_store s, jsonb_each(case when jsonb_typeof(s.data->'daily')='object' then s.data->'daily' else '{}' end) dl,
             jsonb_each(case when jsonb_typeof(dl.value)='object' then dl.value else '{}' end) v
        where s.key='newActionKidsV1' and v.key like p_month||'-%' group by 1)
 select e.pid, coalesce(p.nm,'—'), g.gname, g.br, g.tch, g.dir,
   case when g.dir in ('Kids','Rus tili','Turk tili') then coalesce(kd.s,0)
        when g.turbo and g.dir='Ingliz tili' then (coalesce(eng.s,0)+coalesce(ball.s,0)+coalesce(fin.s,0))*0.5
        else coalesce(eng.s,0)+coalesce(ball.s,0)+coalesce(fin.s,0) end
 from e join g on g.gname=e.gname
 left join p on p.pid=e.pid
 left join eng on eng.pid=e.pid and eng.gname=e.gname
 left join ball on ball.pid=e.pid and ball.gname=e.gname
 left join fin on fin.pid=e.pid and fin.gname=e.gname
 left join kd on kd.pid=e.pid
$$;
revoke all on function app_private.rating_rows(text) from public, anon, authenticated;

-- Supporter «Ball» jadvali uchun: urinish oyi, vaqti, birinchi ekani
CREATE OR REPLACE FUNCTION public.sup_group_scores(p_group text)
 RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO ''
AS $function$
declare c jsonb; sc jsonb; app jsonb; wk jsonb; wt jsonb;
begin
 if app_private.current_role() is distinct from 'supporter' then raise exception 'ruxsat yo''q'; end if;
 c := app_private.st_ctx();
 if c->>'mode' is distinct from 'sup' then raise exception 'ruxsat yo''q'; end if;
 sc := app_private.st_rs_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'), c);
 if p_group is null or not coalesce((sc->'g') ? p_group,false) then raise exception 'ruxsat yo''q'; end if;
 select s.data->'u' into app from app_private.app_state_store s where s.key='newActionStudentAppV1';
 select s.data->'items' into wk from app_private.app_state_store s where s.key='newActionStudentWorksV1';
 select s.data->'u' into wt from app_private.app_state_store s where s.key='newActionWordTestV1';
 return (select coalesce(jsonb_object_agg(q.pid,jsonb_build_object('a',q.a,'b',q.b)),'{}'::jsonb) from (
  select p.pid,
   (select coalesce(jsonb_agg(jsonb_build_object('mod',x->'mod','lv',x->'lv','sec',x->'sec','score',x->'score','max',x->'max','first',x->'first','month',x->'month','at',x->'at','group',x->'group','ws',
      case when coalesce(x->>'workId','')<>'' then (select w->'score' from jsonb_array_elements(case when jsonb_typeof(wk)='array' then wk else '[]' end) w where w->>'id'=x->>'workId' limit 1) end)),'[]'::jsonb)
     from jsonb_array_elements(case when jsonb_typeof(app->p.pid->'attempts')='array' then app->p.pid->'attempts' else '[]' end) x where x->>'group'=p_group) a,
   (select coalesce(jsonb_agg(k),'[]'::jsonb) from jsonb_each(case when jsonb_typeof(wt->p.pid)='object' then wt->p.pid else '{}' end) t(k,v)
     where jsonb_typeof(v)='object' and v->'passed'='true'::jsonb and v->'bonus' is distinct from 'false'::jsonb) b
  from (select distinct e->>'personId' pid from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'enrollments')='array' then s.data->'enrollments' else '[]' end) e
    where s.key='newActionDirectorSharedV1' and e->>'group'=p_group and e->>'personId' is not null) p) q);
end $function$;
revoke all on function public.sup_group_scores(text) from public, anon;
grant execute on function public.sup_group_scores(text) to authenticated;
