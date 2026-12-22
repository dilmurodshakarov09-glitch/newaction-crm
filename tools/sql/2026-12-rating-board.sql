-- ============================================================================
-- Umumiy o'quvchilar reytingi (2026-12-20): barcha yo'nalishlar bitta o'lchovda.
--  Oylik ball:
--   * Ingliz tili: shu oydagi BIRINCHI urinish ballari (newActionStudentAppV1.u[pid].attempts, first=true, month=oy;
--     urinish ustoz tekshiradigan ishga bog'liq bo'lsa (workId) — ustoz bahosi, max dan oshmaydi) + shu oydagi final exam.
--     (bir dars qismida ~35, bir modulda ko'pi bilan 70 ball).
--   * Kids/Rus/Turk: ustoz har darsda qo'yadigan kunlik ballar (newActionKidsV1.daily[pid][sana], 0..35) yig'indisi.
--  public.rating_board(p_month) — kirgan har kim (xodim yoki o'quvchi) uchun: ism, guruh, filial, ustoz, yo'nalish, ball, me.
--  Telefon, PIN, personId qaytarilmaydi. Qaytarish: 2026-12-rating-board.rollback.sql
-- ============================================================================
create or replace function app_private.rating_rows(p_month text)
returns table(pid text, name text, grp text, branch text, teacher text, direction text, pts numeric)
language sql stable security definer set search_path to '' as $$
 with d as (select data from app_private.app_state_store where key='newActionDirectorSharedV1'),
 g as (select x->>'name' gname, coalesce(x->>'branch','') br, coalesce(x->>'teacher','') tch, coalesce(nullif(x->>'direction',''),'Ingliz tili') dir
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
        else coalesce(eng.s,0)+coalesce(fin.s,0) end
 from e join g on g.gname=e.gname
 left join p on p.pid=e.pid
 left join eng on eng.pid=e.pid and eng.gname=e.gname
 left join fin on fin.pid=e.pid
 left join kd on kd.pid=e.pid
$$;

create or replace function public.rating_board(p_month text)
returns jsonb language plpgsql stable security definer set search_path to '' as $$
declare me text; ok boolean;
begin
 if p_month is null or p_month !~ '^[0-9]{4}-[0-9]{2}$' then raise exception 'oy noto''g''ri'; end if;
 select true into ok from public.profiles where id=(select auth.uid()) and active;
 if not coalesce(ok,false) then raise exception 'ruxsat yo''q'; end if;
 begin me := app_private.student_pid()::text; exception when others then me := null; end;
 return (select coalesce(jsonb_agg(jsonb_build_object('name',r.name,'group',r.grp,'branch',r.branch,'teacher',r.teacher,'dir',r.direction,'pts',r.pts,'me',(me is not null and r.pid=me)) order by r.pts desc, r.name),'[]'::jsonb)
   from app_private.rating_rows(p_month) r);
end $$;
revoke all on function public.rating_board(text) from public, anon;
grant execute on function public.rating_board(text) to authenticated;
revoke all on function app_private.rating_rows(text) from public, anon, authenticated;
