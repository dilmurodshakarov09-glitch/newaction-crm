-- 2026-12-lesson-ball.sql ni qaytaradi (oldingi ta'riflar)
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
 fin as (select coalesce(x->>'studentId','') pid, coalesce(x->>'group','') gname, sum(least(35::numeric, (x->>'pts')::numeric)) s
         from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'examRating')='array' then s.data->'examRating' else '[]' end) x
         where s.key='newActionStudentOutcomesV1' and coalesce(x->>'pts','') ~ '^[0-9]+(\.[0-9]+)?$'
           and left(coalesce(x->>'date',''),7)=p_month group by 1,2),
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
 left join fin on fin.pid=e.pid and fin.gname=e.gname
 left join kd on kd.pid=e.pid
$$;
revoke all on function app_private.rating_rows(text) from public, anon, authenticated;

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
   (select coalesce(jsonb_agg(jsonb_build_object('mod',x->'mod','lv',x->'lv','sec',x->'sec','score',x->'score','ws',
      case when coalesce(x->>'workId','')<>'' then (select w->'score' from jsonb_array_elements(case when jsonb_typeof(wk)='array' then wk else '[]' end) w where w->>'id'=x->>'workId' limit 1) end)),'[]'::jsonb)
     from jsonb_array_elements(case when jsonb_typeof(app->p.pid->'attempts')='array' then app->p.pid->'attempts' else '[]' end) x where x->>'group'=p_group) a,
   (select coalesce(jsonb_agg(k),'[]'::jsonb) from jsonb_each(case when jsonb_typeof(wt->p.pid)='object' then wt->p.pid else '{}' end) t(k,v)
     where jsonb_typeof(v)='object' and v->'passed'='true'::jsonb and v->'bonus' is distinct from 'false'::jsonb) b
  from (select distinct e->>'personId' pid from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'enrollments')='array' then s.data->'enrollments' else '[]' end) e
    where s.key='newActionDirectorSharedV1' and e->>'group'=p_group and e->>'personId' is not null) p) q);
end $function$;
revoke all on function public.sup_group_scores(text) from public, anon;
grant execute on function public.sup_group_scores(text) to authenticated;

drop function if exists app_private.ball10(numeric);
