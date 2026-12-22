-- ============================================================================
-- O'qituvchi ↔ guruh bog'lanishi ID bo'yicha (2026-12-20)
--  Guruhda `teacherId` = xodimlar reestridagi o'qituvchi id (brauzerda teacher-link.js yozadi).
--  * st_ctx(): o'qituvchi uchun 'tid' — profil telefoni (oxirgi 9 raqam) bo'yicha reestrdagi o'qituvchi id.
--  * st_ds_merge_teacher(db,cl,t,tid): o'qituvchi o'z guruhini ism YOKI teacherId bo'yicha taniydi,
--    shuning uchun ism o'zgarsa ham modul/skill/baho kiritish to'xtab qolmaydi.
--  * Eski 3 argumentli funksiya tid ni st_ctx()'dan olib 4 argumentlisini chaqiradi (state_merge o'zgarmaydi).
--  Qaytarish: 2026-12-teacher-id-link.rollback.sql
-- ============================================================================
CREATE OR REPLACE FUNCTION app_private.st_ctx()
 RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO ''
AS $function$
declare jr text := coalesce(current_setting('request.jwt.claims',true),'')::text; cr text; r text; bid uuid; nm text; bn text; ph text; tid text;
begin
 cr := case when jr='' then null else (jr::jsonb)->>'role' end;
 if cr is null or cr not in ('anon','authenticated') then return '{"mode":"full"}'; end if;
 select p.role::text, p.branch_id, p.full_name, p.phone into r, bid, nm, ph from public.profiles p where p.id=(select auth.uid()) and p.active;
 if r is null then return '{"mode":"none"}'; end if;
 if r='super_admin' then return '{"mode":"full"}'; end if;
 if r='teacher' then
  ph := right(regexp_replace(coalesce(ph,''),'\D','','g'),9);
  if length(ph)=9 then
   select x->>'id' into tid from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
    where s.key='newActionStaffRegistryV1' and coalesce(x->>'role','') ~* 'o.qituvchi'
      and right(regexp_replace(coalesce(x->>'phone',''),'\D','','g'),9)=ph
    order by (coalesce(x->>'status','') in ('Arxiv','Nofaol','Bo‘shatilgan','O‘chirilgan')) limit 1;
  end if;
  return jsonb_build_object('mode','teacher','t',lower(btrim(coalesce(nm,''))),'tid',coalesce(tid,''));
 end if;
 if r in ('manager','branch_admin','admin') and bid is not null then
  select lower(btrim(b.name)) into bn from public.branches b where b.id=bid;
  if bn is not null then return jsonb_build_object('mode','branch','r',r,'b',bn,'reals',(select coalesce(jsonb_agg(lower(btrim(name))),'[]'::jsonb) from public.branches)); end if;
 end if;
 return '{"mode":"staff"}';
end $function$;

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
   false, false, array['course','module','part','skills','exams','klevel','kmod','book'], 'name');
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

CREATE OR REPLACE FUNCTION app_private.st_ds_merge_teacher(db jsonb, cl jsonb, t text)
 RETURNS jsonb LANGUAGE sql STABLE SET search_path TO ''
AS $function$ select app_private.st_ds_merge_teacher(db, cl, t, app_private.st_ctx()->>'tid') $function$;
