-- Supporter: guruh ichidagi «Reyting ballari» jadvali (modul/skill ballari) uchun — faqat o'qish, faqat o'z filiali guruhi.
-- Oyna ochilganda bitta guruh so'raladi (butun StudentApp supporterga sinxronlanmaydi). Javob matni, tekshiruv, vaqt, insho berilmaydi:
-- faqat modul, daraja, bo'lim, ball va (insho/speaking bo'lsa) ustoz bahosi. Test: python3 tests/db/sup_group_scores_test.py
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
