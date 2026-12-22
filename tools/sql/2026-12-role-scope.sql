-- ============================================================================
-- Rollar bo'yicha ma'lumot chegarasi (2026-12-22, Dilmurod: CRM tekshiruvi 1-2-bandlar)
--  * Mobilograf / marketing roli: app_state dan hech narsa o'qimaydi va yozmaydi
--    (mobilograf paneli faqat edge `content-plan` orqali ishlaydi, u service key bilan o'qiydi).
--  * Supporter: faqat o'z filiali guruhlari, ulardagi o'quvchilar (ism, telefon), davomat,
--    imtihon natijalari va reyting ballari — faqat o'qish. Moliya, lidlar, balans, PIN yo'q.
--    O'zining ish yozuvlari: kuzatuv/ishlar (SupporterV1 o'z qatori), o'z davomati, o'z
--    topshiriq javobi, o'z qabul grafigi. Oylik oynasi uchun faqat o'z oylik/avans/jarima qatorlari.
--  * O'qituvchi: faqat o'z guruhlari va ulardagi o'quvchilar. Boshqa o'quvchilarning natijalari,
--    hamma xodimlarning davomati, topshiriqlar, Kids ballari endi butunlay qayta yozilmaydi:
--    server faqat o'z qismini qabul qiladi (qolgani bazadagidek qoladi).
--  * Supporter/o'qituvchi/mobilograf state_del (kalitni butunlay o'chirish) qila olmaydi.
-- Qaytarish: 2026-12-role-scope.rollback.sql
-- ============================================================================
begin;

-- 1) Kontekst: supporter va marketing uchun alohida rejim
CREATE OR REPLACE FUNCTION app_private.st_ctx()
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare jr text := coalesce(current_setting('request.jwt.claims',true),'')::text; cr text; r text; bid uuid; nm text; bn text; ph text; tid text; rn text;
begin
 cr := case when jr='' then null else (jr::jsonb)->>'role' end;
 if cr is null or cr not in ('anon','authenticated') then return '{"mode":"full"}'; end if;
 select p.role::text, p.branch_id, p.full_name, p.phone into r, bid, nm, ph from public.profiles p where p.id=(select auth.uid()) and p.active;
 if r is null then return '{"mode":"none"}'; end if;
 if r='super_admin' then return '{"mode":"full"}'; end if;
 if r='marketing' then return '{"mode":"mk"}'; end if;
 if r in ('teacher','supporter') then
  ph := right(regexp_replace(coalesce(ph,''),'\D','','g'),9);
  if length(ph)=9 then
   select x->>'id', x->>'name' into tid, rn from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
    where s.key='newActionStaffRegistryV1'
      and right(regexp_replace(coalesce(x->>'phone',''),'\D','','g'),9)=ph
      and (r<>'teacher' or coalesce(x->>'role','') ~* 'o.qituvchi')
    order by (coalesce(x->>'status','') in ('Arxiv','Nofaol','Bo‘shatilgan','O‘chirilgan')),
             (r='supporter' and coalesce(x->>'role','') !~* 'supporter') limit 1;
  end if;
  if r='teacher' then
   return jsonb_build_object('mode','teacher','t',lower(btrim(coalesce(nm,''))),'tid',coalesce(tid,''),'nm',coalesce(rn,nm,''));
  end if;
  if bid is not null then select lower(btrim(b.name)) into bn from public.branches b where b.id=bid; end if;
  return jsonb_build_object('mode','sup','b',coalesce(bn,''),'rid',coalesce(tid,''),'nm',coalesce(rn,nm,''));
 end if;
 if r in ('manager','branch_admin','admin') and bid is not null then
  select lower(btrim(b.name)) into bn from public.branches b where b.id=bid;
  if bn is not null then return jsonb_build_object('mode','branch','r',r,'b',bn,'reals',(select coalesce(jsonb_agg(lower(btrim(name))),'[]'::jsonb) from public.branches)); end if;
 end if;
 return '{"mode":"staff"}';
end $function$;

-- 2) Kalitlar ro'yxati (klient shu bo'yicha nimani yozishini biladi)
CREATE OR REPLACE FUNCTION app_private.state_acl_json()
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
 select case
  when app_private.current_role() in ('super_admin','manager','branch_admin','admin') then jsonb_build_object('role',app_private.current_role(),'all',true,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role()='supporter' then jsonb_build_object('role','supporter','all',false,'deny',jsonb_build_array('newActionStaffRegistryV1'),
   'rw',jsonb_build_array('newActionSupporterV1','newActionAttendanceV2','newActionAttendanceDemo','newActionTasksV2','newActionSupBookingsV1'),
   'ro',jsonb_build_array('newActionDirectorSharedV1','newActionDirectorSettingsDemoV1','newActionHolidaysV1','newActionKidsV1','newActionStudentOutcomesV1',
     'newActionStaffRatingPubV1','newActionPayrollDemoV1','newActionFinanceMockV1','newActionPayAdjustV1','newActionEmployeeRoadmapDemoV1'),
   'prefix_ro',jsonb_build_array('newActionDemo'))
  when app_private.current_role()='marketing' then jsonb_build_object('role','marketing','all',false,'deny',jsonb_build_array('newActionStaffRegistryV1'),'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role()='teacher' then jsonb_build_object('role','teacher','all',false,'deny','[]'::jsonb,
   'rw',jsonb_build_array('newActionDirectorSharedV1','newActionStudentAppV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionWordTestV1','newActionKidsV1','newActionAttendanceV2','newActionAttendanceDemo','newActionTeacherObsV1','newActionTeacherReviewV1','newActionWorkAttachmentsV1','newActionWordlistV1','newActionNoticesV1','newActionTasksV2','newActionSpeakAudioV1'),
   'ro',jsonb_build_array('newActionContentV1','newActionHolidaysV1','newActionDirectorSettingsDemoV1','newActionSupporterV1','newActionLedgerEditsV1','newActionEmployeeRoadmapDemoV1','newActionStaffRatingPubV1'),
   'prefix_ro',jsonb_build_array('newActionDemo'))
  else jsonb_build_object('role',coalesce(app_private.current_role(),''),'all',false,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
 end $function$;

CREATE OR REPLACE FUNCTION app_private.state_can(k text, w boolean)
 RETURNS boolean
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare a jsonb := app_private.state_acl_json();
begin
 if (a->'deny') ? k then return false; end if;
 if (a->>'all')::boolean then return true; end if;
 if (a->'rw') ? k then return true; end if;
 if exists(select 1 from jsonb_array_elements_text(coalesce(a->'prefix_rw','[]'::jsonb)) p where k like p||'%') then return true; end if;
 if not w and (a->'ro') ? k then return true; end if;
 if not w and exists(select 1 from jsonb_array_elements_text(coalesce(a->'prefix_ro','[]'::jsonb)) p where k like p||'%') then return true; end if;
 return false;
end $function$;

-- 3) Yordamchilar
-- O'z guruhlari (o'qituvchi) yoki o'z filiali guruhlari (supporter) va ulardagi o'quvchilar
CREATE OR REPLACE FUNCTION app_private.st_rs_scope(ds jsonb, c jsonb)
 RETURNS jsonb LANGUAGE plpgsql IMMUTABLE SET search_path TO ''
AS $function$
declare g text[]; p text[]; m text := c->>'mode'; t text := coalesce(c->>'t',''); tid text := coalesce(c->>'tid',''); b text := coalesce(c->>'b','');
begin
 select coalesce(array_agg(x->>'name'),'{}') into g from jsonb_array_elements(case when jsonb_typeof(ds->'groups')='array' then ds->'groups' else '[]' end) x
  where x->>'name' is not null and (
   (m='teacher' and ((t<>'' and lower(btrim(coalesce(x->>'teacher','')))=t) or (tid<>'' and coalesce(x->>'teacherId','')=tid)))
   or (m='sup' and b<>'' and lower(btrim(coalesce(x->>'branch','')))=b));
 select coalesce(array_agg(distinct e->>'personId'),'{}') into p from jsonb_array_elements(case when jsonb_typeof(ds->'enrollments')='array' then ds->'enrollments' else '[]' end) e
  where e->>'group' = any(g) and e->>'personId' is not null;
 return jsonb_build_object('g',to_jsonb(g),'p',to_jsonb(p));
end $function$;

CREATE OR REPLACE FUNCTION app_private.st_rs_part_view(arr jsonb, f1 text, v1 text[], f2 text, v2 text[])
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 select case when arr is null or jsonb_typeof(arr)<>'array' then arr else
  coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(arr) with ordinality t(x,o)
    where (x->>f1) = any(v1) or (f2 is not null and (x->>f2) = any(coalesce(v2,'{}')))),'[]'::jsonb) end $function$;

-- massiv qatorining o'ziga xosligi: id, bo'lmasa imtihon natijasi kaliti
CREATE OR REPLACE FUNCTION app_private.st_rs_ident(x jsonb)
 RETURNS text LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$ select coalesce(x->>'id', case when x ? 'examId' then (x->>'examId')||'|'||coalesce(x->>'studentId','')||'|'||coalesce(x->>'attempt','1') end, x::text) $function$;

-- f1=any(v1) yoki f2=any(v2) — klient ko'rgan "o'z" qatorlari: klientdagi holat bilan almashtiriladi (yo'q bo'lsa o'chadi);
-- f1=any(ad) — hozir o'ziniki, lekin klient hali ko'rmagan guruhlar: faqat qo'shiladi/yangilanadi, o'chmaydi;
-- qolgan qatorlar bazadagidek, tartib saqlanadi. Klient massiv yubormasa — o'zgarishsiz.
CREATE OR REPLACE FUNCTION app_private.st_rs_part_merge(db jsonb, cl jsonb, f1 text, v1 text[], f2 text, v2 text[], ad text[])
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 with d0 as (select x, o, app_private.st_rs_ident(x) k,
    coalesce((x->>f1) = any(v1),false) or (f2 is not null and coalesce((x->>f2) = any(v2),false)) own, coalesce((x->>f1) = any(ad),false) adg
   from jsonb_array_elements(case when jsonb_typeof(db)='array' then db else '[]' end) with ordinality t(x,o)),
 d as (select *, row_number() over (partition by k, (own or adg) order by o) rn from d0),
 c as (select x, o i, app_private.st_rs_ident(x) k, row_number() over (partition by app_private.st_rs_ident(x) order by o) rn
   from jsonb_array_elements(case when jsonb_typeof(cl)='array' then cl else '[]' end) with ordinality t(x,o)
   where coalesce((x->>f1) = any(v1),false) or (f2 is not null and coalesce((x->>f2) = any(v2),false)) or coalesce((x->>f1) = any(ad),false)),
 m as (select d.o, d.own, d.x dx, c.x cx, c.i from d left join c on (d.own or d.adg) and c.k=d.k and c.rn=d.rn),
 r as (select o::numeric pos, coalesce(cx,dx) x from m where not own or cx is not null
  union all
  select case when c.i < (select min(m.i) from m) then c.i - 1000000000 else c.i + 1000000000 end, c.x from c where not exists (select 1 from m where m.i=c.i))
 select case when cl is null or jsonb_typeof(cl)<>'array' then db else coalesce((select jsonb_agg(x order by pos) from r),'[]'::jsonb) end $function$;

-- hech narsa yo'qotmaydigan birlashtirish (klient ko'rmagan o'quvchi yozuvlari uchun)
CREATE OR REPLACE FUNCTION app_private.st_rs_deep(db jsonb, cl jsonb)
 RETURNS jsonb LANGUAGE plpgsql IMMUTABLE SET search_path TO ''
AS $function$
begin
 if cl is null then return db; end if;
 if db is null then return cl; end if;
 if jsonb_typeof(db)='object' and jsonb_typeof(cl)='object' then
  return coalesce((select jsonb_object_agg(k, app_private.st_rs_deep(db->k, cl->k)) from (select jsonb_object_keys(db) k union select jsonb_object_keys(cl)) q),'{}'::jsonb);
 end if;
 if jsonb_typeof(db)='array' and jsonb_typeof(cl)='array' then
  return db || coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(cl) with ordinality t(x,o) where not exists (select 1 from jsonb_array_elements(db) y where y=x)),'[]'::jsonb);
 end if;
 return cl;
end $function$;

-- faqat ruxsat etilgan kalitlar (ok): klient ko'rganlari (seen) almashtiriladi, ko'rmaganlari birlashtiriladi; hech bir kalit o'chmaydi
CREATE OR REPLACE FUNCTION app_private.st_rs_keymap_upsert(db jsonb, cl jsonb, ok text[], seen text[])
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 select (case when jsonb_typeof(db)='object' then db else '{}'::jsonb end)
  || coalesce((select jsonb_object_agg(k, case when k = any(seen) then v else app_private.st_rs_deep(db->k, v) end)
     from jsonb_each(case when jsonb_typeof(cl)='object' then cl else '{}' end) t(k,v) where k = any(ok)),'{}'::jsonb) $function$;

-- xodim davomati: faqat o'z yozuvlari (kalit "id8|sana"), o'z jadvali va o'z tarixi
CREATE OR REPLACE FUNCTION app_private.st_rs_own_records(d jsonb, rid text)
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 select case when jsonb_typeof(d)<>'object' then d else d
  || jsonb_build_object('records',coalesce((select jsonb_object_agg(k,v) from jsonb_each(case when jsonb_typeof(d->'records')='object' then d->'records' else '{}' end) t(k,v)
        where rid<>'' and split_part(k,'|',1)=left(rid,8)),'{}'::jsonb))
  || case when d ? 'schedules' then jsonb_build_object('schedules',coalesce((select jsonb_object_agg(k,v) from jsonb_each(case when jsonb_typeof(d->'schedules')='object' then d->'schedules' else '{}' end) t(k,v)
        where rid<>'' and k=left(rid,8)),'{}'::jsonb)) else '{}'::jsonb end
  || case when jsonb_typeof(d->'history')='array' then jsonb_build_object('history',coalesce((select jsonb_agg(x order by o) from jsonb_array_elements(d->'history') with ordinality t(x,o)
        where rid<>'' and coalesce(x->>'id','')=left(rid,8)),'[]'::jsonb)) else '{}'::jsonb end end $function$;

-- topshiriqlar: faqat o'ziga berilganlari, boshqalarning javobi ko'rinmaydi
CREATE OR REPLACE FUNCTION app_private.st_rs_tasks_view(d jsonb, rid text)
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 select case when jsonb_typeof(d)<>'object' or jsonb_typeof(d->'tasks')<>'array' then d else d || jsonb_build_object('tasks',
  coalesce((select jsonb_agg(x || jsonb_build_object('pr', case when jsonb_typeof(x->'pr')='object' and (x->'pr') ? rid then jsonb_build_object(rid, x->'pr'->rid) else '{}'::jsonb end) order by o)
   from jsonb_array_elements(d->'tasks') with ordinality t(x,o)
   where rid<>'' and ((jsonb_typeof(x->'pr')='object' and (x->'pr') ? rid)
     or exists(select 1 from jsonb_array_elements(case when jsonb_typeof(x->'assignees')='array' then x->'assignees' else '[]' end) a where coalesce(a->>'id', a#>>'{}')=rid))),'[]'::jsonb)) end $function$;

-- topshiriqlar: faqat o'z javobi (pr[rid]) qabul qilinadi; yangi topshiriq qo'shilmaydi
CREATE OR REPLACE FUNCTION app_private.st_rs_tasks_merge(db jsonb, cl jsonb, rid text)
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$
 select case when jsonb_typeof(db)<>'object' or jsonb_typeof(db->'tasks')<>'array' or rid='' then coalesce(db,'{}'::jsonb) else db || jsonb_build_object('tasks',
  coalesce((select jsonb_agg(case when c.pr is not null and ((jsonb_typeof(x->'pr')='object' and (x->'pr') ? rid)
       or exists(select 1 from jsonb_array_elements(case when jsonb_typeof(x->'assignees')='array' then x->'assignees' else '[]' end) a where coalesce(a->>'id', a#>>'{}')=rid))
     then x || jsonb_build_object('pr', (case when jsonb_typeof(x->'pr')='object' then x->'pr' else '{}'::jsonb end) || jsonb_build_object(rid, c.pr)) else x end order by o)
   from jsonb_array_elements(db->'tasks') with ordinality t(x,o)
   left join lateral (select y->'pr'->rid pr from jsonb_array_elements(case when jsonb_typeof(cl->'tasks')='array' then cl->'tasks' else '[]' end) y
     where y->>'id'=x->>'id' and jsonb_typeof(y->'pr')='object' and (y->'pr') ? rid limit 1) c on true),'[]'::jsonb)) end $function$;

-- guruh/o'quvchi ma'lumoti: o'qituvchiga o'z guruhlari, supporterga o'z filiali (moliyasiz)
CREATE OR REPLACE FUNCTION app_private.st_rs_ds_view(ds jsonb, sc jsonb, sup boolean)
 RETURNS jsonb LANGUAGE plpgsql IMMUTABLE SET search_path TO ''
AS $function$
declare g text[] := array(select jsonb_array_elements_text(sc->'g')); p text[] := array(select jsonb_array_elements_text(sc->'p'));
 money text[] := array['balance','payPromise','payPromiseBy','discount','discountNote','payments'];
begin
 if jsonb_typeof(ds)<>'object' then return ds; end if;
 return (ds - 'marketingShares') || jsonb_build_object(
  'groups',(select coalesce(jsonb_agg(case when sup then x - 'price' else x end order by o),'[]') from jsonb_array_elements(case when jsonb_typeof(ds->'groups')='array' then ds->'groups' else '[]' end) with ordinality t(x,o) where x->>'name' = any(g)),
  'enrollments',(select coalesce(jsonb_agg(case when sup then x - money else x end order by o),'[]') from jsonb_array_elements(case when jsonb_typeof(ds->'enrollments')='array' then ds->'enrollments' else '[]' end) with ordinality t(x,o) where x->>'group' = any(g)),
  'people',(select coalesce(jsonb_agg(case when sup then (select coalesce(jsonb_object_agg(k,v),'{}') from jsonb_each(x) t2(k,v) where k = any(array['id','name','phone','phone2','directions'])) else x - 'pin' end order by o),'[]')
     from jsonb_array_elements(case when jsonb_typeof(ds->'people')='array' then ds->'people' else '[]' end) with ordinality t(x,o) where x->>'id' = any(p)),
  'events',(select coalesce(jsonb_agg(x order by o),'[]') from jsonb_array_elements(case when jsonb_typeof(ds->'events')='array' then ds->'events' else '[]' end) with ordinality t(x,o)
     where x->>'group' = any(g) and (not sup or coalesce(x->>'type','') in ('attendance','group-module'))));
end $function$;

-- qiymat bo'lsa kalitni qo'yadi (null qo'ymaydi)
CREATE OR REPLACE FUNCTION app_private.st_rs_put(o jsonb, k text, v jsonb)
 RETURNS jsonb LANGUAGE sql IMMUTABLE SET search_path TO ''
AS $function$ select case when v is null then o else coalesce(o,'{}'::jsonb) || jsonb_build_object(k,v) end $function$;

-- 4) O'qish: rol bo'yicha ko'rinish
CREATE OR REPLACE FUNCTION app_private.state_view(k text, d jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; vg text[]; sids text[]; rid text; nm text; res jsonb;
begin
 if m='full' or d is null then return d; end if;
 if k='newActionStaffRegistryV1' and jsonb_typeof(d->'list')='array' then
  d := jsonb_set(d,'{list}',(select coalesce(jsonb_agg(case when m='branch' and c->>'r'='manager' and lower(btrim(coalesce(x->>'branch','')))=b then x else x - 'pin' end order by o),'[]')
    from jsonb_array_elements(d->'list') with ordinality t(x,o)));
 end if;
 if m='mk' then return null; end if;
 if m in ('teacher','sup') then
  rid := case when m='teacher' then coalesce(c->>'tid','') else coalesce(c->>'rid','') end; nm := coalesce(c->>'nm','');
  if k in ('newActionAttendanceV2','newActionAttendanceDemo') then return app_private.st_rs_own_records(d,rid); end if;
  if k='newActionTasksV2' then return app_private.st_rs_tasks_view(d,rid); end if;
  if k='newActionEmployeeRoadmapDemoV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'assignments',(select coalesce(jsonb_object_agg(kk,vv),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(d->'assignments')='object' then d->'assignments' else '{}' end) t(kk,vv)
     where kk = (case when m='teacher' then 'teacher|' else 'supporter|' end)||nm));
  end if;
  if k in ('newActionDirectorSharedV1','newActionKidsV1','newActionStudentAppV1','newActionWordTestV1','newActionWordlistV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionNoticesV1','newActionLedgerEditsV1') then
   sc := app_private.st_rs_scope(case when k='newActionDirectorSharedV1' then d else (select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1') end, c);
   vg := array(select jsonb_array_elements_text(sc->'g')); vp := array(select jsonb_array_elements_text(sc->'p'));
  end if;
  if k='newActionDirectorSharedV1' then return app_private.st_rs_ds_view(d, sc, m='sup'); end if;
  if jsonb_typeof(d)='object' then
   if k in ('newActionStudentAppV1','newActionWordTestV1') then
    res := app_private.st_rs_put(d,'u',case when d ? 'u' then app_private.st_keymap_view(d->'u',vp) end);
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
   if k='newActionKidsV1' then
    res := app_private.st_rs_put(d,'daily',case when d ? 'daily' then app_private.st_keymap_view(d->'daily',vp) end);
    res := app_private.st_rs_put(res,'grades',app_private.st_rs_part_view(d->'grades','group',vg,null,null));
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
   if k='newActionStudentOutcomesV1' then
    res := app_private.st_rs_put(d,'finalExams',app_private.st_rs_part_view(d->'finalExams','group',vg,null,null));
    res := app_private.st_rs_put(res,'examRating',app_private.st_rs_part_view(d->'examRating','group',vg,null,null));
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
  end if;
  if m='teacher' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   if k='newActionWordlistV1' then return app_private.st_rs_put(d,'u',case when d ? 'u' then app_private.st_keymap_view(d->'u',vp || case when rid<>'' then array['T'||rid] else '{}'::text[] end) end) || jsonb_build_object('_scope',sc); end if;
   if k='newActionStudentWorksV1' then return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','group',vg,null,null)) || jsonb_build_object('_scope',sc); end if;
   if k='newActionNoticesV1' then return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','group',vg,'teacher',array[nm])) || jsonb_build_object('_scope',sc); end if;
   if k='newActionSupporterV1' then
    return app_private.st_rs_put(d,'people',(select coalesce(jsonb_object_agg(kk, jsonb_build_object('obs',coalesce((select jsonb_agg(ob order by oo) from jsonb_array_elements(case when jsonb_typeof(vv->'obs')='array' then vv->'obs' else '[]' end) with ordinality t2(ob,oo)
       where nm<>'' and coalesce(ob->>'teacher','')=nm),'[]'::jsonb))),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(d->'people')='object' then d->'people' else '{}' end) t(kk,vv)));
   end if;
   if k='newActionLedgerEditsV1' then return app_private.st_keymap_view(d,array(select x from jsonb_object_keys(d) x where split_part(x,'|',2) = any(vp))); end if;
   return d;
  end if;
  -- supporter
  if k='newActionSupporterV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'people',case when rid<>'' and jsonb_typeof(d->'people')='object' and (d->'people') ? rid then jsonb_build_object(rid,d->'people'->rid) else '{}'::jsonb end);
  end if;
  if k='newActionPayrollDemoV1' then
   if jsonb_typeof(d)<>'object' then return null; end if;
   return jsonb_build_object('salaryVisibility',d->'salaryVisibility','approvals',coalesce((select jsonb_agg(a || jsonb_build_object('rows',r.rows) order by o)
     from jsonb_array_elements(case when jsonb_typeof(d->'approvals')='array' then d->'approvals' else '[]' end) with ordinality t(a,o)
     cross join lateral (select jsonb_agg(x) rows from jsonb_array_elements(case when jsonb_typeof(a->'rows')='array' then a->'rows' else '[]' end) x where nm<>'' and coalesce(x->>'name','')=nm) r
     where r.rows is not null),'[]'::jsonb));
  end if;
  if k='newActionFinanceMockV1' then
   if jsonb_typeof(d)<>'object' then return null; end if;
   return jsonb_build_object('payroll',coalesce(app_private.st_rs_part_view(d->'payroll','name',array[nm],null,null),'[]'::jsonb),
    'expenses',coalesce(app_private.st_rs_part_view(d->'expenses','payrollWorker',array[nm],null,null),'[]'::jsonb),'payments','[]'::jsonb,'debts','[]'::jsonb);
  end if;
  if k='newActionPayAdjustV1' then return coalesce(app_private.st_rs_part_view(case when jsonb_typeof(d)='array' then d else '[]' end,'worker',array[nm],null,null),'[]'::jsonb); end if;
  if k='newActionSupBookingsV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','sup',array[rid],null,null));
  end if;
  return d;
 end if;
 if m<>'branch' then return d; end if;
 if k='newActionDirectorSharedV1' then return app_private.st_ds_view(d,b,reals); end if;
 if k='newActionFinanceMockV1' then
  return d || jsonb_build_object('payments',(select case when jsonb_typeof(d->'payments')<>'array' then d->'payments' else coalesce(jsonb_agg(
     case when app_private.st_brvis(x,b,reals) then x else (select coalesce(jsonb_object_agg(kk,vv),'{}') from jsonb_each(x) t2(kk,vv) where kk = any(array['id','date','createdAt','amount','branch','group'])) end order by o),'[]') end
     from jsonb_array_elements(case when jsonb_typeof(d->'payments')='array' then d->'payments' else '[]' end) with ordinality t(x,o)),'expenses',app_private.st_brarr_view(d->'expenses',b,reals),
   'debts',app_private.st_brarr_view(d->'debts',b,reals),'payroll',app_private.st_brarr_view(d->'payroll',b,reals));
 end if;
 if k='newActionDirectorLeadsDemoV1' then
  return d || jsonb_build_object('leads',d->'leads','deleted',app_private.st_brarr_view(d->'deleted',b,reals));
 end if;
 if k='newActionStaffRegistryV1' then
  return d || jsonb_build_object('list',app_private.st_brarr_view(d->'list',b,reals),'history',app_private.st_brarr_view(d->'history',b,reals));
 end if;
 if k='newActionDirectorSettingsDemoV1' then
  return d || jsonb_build_object('rooms',app_private.st_brarr_view(d->'rooms',b,reals),'holidays',app_private.st_brarr_view(d->'holidays',b,reals),
   'branchCourses',app_private.st_brmap_view(d->'branchCourses',b,reals),'branchGeo',app_private.st_brmap_view(d->'branchGeo',b,reals));
 end if;
 if k='newActionPayrollDemoV1' then return d || jsonb_build_object('approvals',app_private.st_brarr_view(d->'approvals',b,reals)); end if;
 if k in ('newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1') then
  sc := app_private.st_ds_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),b,reals);
  vp := array(select jsonb_array_elements_text(sc->'vp'));
  if k='newActionStudentLedgerV1' then return d || jsonb_build_object('by',app_private.st_keymap_view(d->'by',vp)); end if;
  if k='newActionStudentAppV1' then return d || jsonb_build_object('u',app_private.st_keymap_view(d->'u',vp)); end if;
  return app_private.st_keymap_view(d,array(select x from jsonb_object_keys(d) x where split_part(x,'|',2) = any(vp)));
 end if;
 if k='newActionAttendanceV2' then
  select coalesce(array_agg(left(x->>'id',8)),'{}') into sids from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
   where s.key='newActionStaffRegistryV1' and app_private.st_brvis(x,b,reals);
  return d || jsonb_build_object('records',app_private.st_keymap_view(d->'records',array(select x from jsonb_object_keys(coalesce(d->'records','{}')) x where split_part(x,'|',1) = any(sids))),
   'schedules',app_private.st_keymap_view(d->'schedules',sids));
 end if;
 return d;
end $function$;

-- 5) Yozish: o'qituvchi/supporter faqat o'z qismini o'zgartiradi
CREATE OR REPLACE FUNCTION app_private.state_merge(k text, db jsonb, cl jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; sids text[]; out jsonb;
 rid text; nm text; vg text[]; cg text[]; ng text[]; sp text[]; res jsonb;
begin
 if m='full' then return cl; end if;
 if m='mk' then return coalesce(db,'{}'::jsonb); end if;
 out := cl;
 if m in ('teacher','sup') then
  rid := case when m='teacher' then coalesce(c->>'tid','') else coalesce(c->>'rid','') end; nm := coalesce(c->>'nm','');
  if m='teacher' and k='newActionDirectorSharedV1' then return app_private.st_ds_merge_teacher(db,cl,c->>'t'); end if;
  if k in ('newActionAttendanceV2','newActionAttendanceDemo') then
   vp := array(select kk from jsonb_object_keys(case when jsonb_typeof(cl->'records')='object' then cl->'records' else '{}' end) kk where rid<>'' and split_part(kk,'|',1)=left(rid,8));
   return coalesce(db,'{}'::jsonb) || jsonb_build_object('records',app_private.st_rs_keymap_upsert(db->'records',cl->'records',vp,vp));
  end if;
  if k='newActionTasksV2' then return app_private.st_rs_tasks_merge(db,cl,rid); end if;
  if m='sup' then
   if rid='' then return coalesce(db,'{}'::jsonb); end if;
   if k='newActionSupporterV1' then
    return coalesce(db,'{}'::jsonb) || jsonb_build_object('people',(case when jsonb_typeof(db->'people')='object' then db->'people' else '{}'::jsonb end)
      || (case when jsonb_typeof(cl->'people')='object' and (cl->'people') ? rid then jsonb_build_object(rid,cl->'people'->rid) else '{}'::jsonb end));
   end if;
   if k='newActionSupBookingsV1' then
    return coalesce(db,'{}'::jsonb) || jsonb_build_object('items',coalesce(app_private.st_rs_part_merge(db->'items',cl->'items','sup',array[rid],null,null,'{}'::text[]),'[]'::jsonb));
   end if;
   return coalesce(db,'{}'::jsonb);
  end if;
  -- o'qituvchi
  if k in ('newActionStudentAppV1','newActionWordTestV1','newActionWordlistV1','newActionKidsV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionNoticesV1') then
   sc := app_private.st_rs_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'), c);
   vg := array(select jsonb_array_elements_text(sc->'g')); vp := array(select jsonb_array_elements_text(sc->'p'));
   -- klient ko'rgan doira (_scope, o'qishda server qo'shadi): shu doiradagisi almashtiriladi; hozirgina qo'shilgan
   -- (klient hali ko'rmagan) guruh/o'quvchi yozuvlari faqat birlashtiriladi — hech narsa o'chmaydi. _scope yo'q (eski sahifa) — hammasini ko'rgan.
   if jsonb_typeof(cl->'_scope')='object' then
    cg := array(select x from unnest(vg) x where coalesce(cl->'_scope'->'g','[]'::jsonb) ? x);
    sp := array(select x from unnest(vp) x where coalesce(cl->'_scope'->'p','[]'::jsonb) ? x);
   else cg := vg; sp := vp; end if;
   ng := array(select x from unnest(vg) x where not x = any(cg));
   res := coalesce(db,'{}'::jsonb) - '_scope';
   if k in ('newActionStudentAppV1','newActionWordTestV1') then return app_private.st_rs_put(res,'u',app_private.st_rs_keymap_upsert(db->'u',cl->'u',vp,sp)); end if;
   if k='newActionWordlistV1' then
    sids := case when rid<>'' then array['T'||rid] else '{}'::text[] end;
    return app_private.st_rs_put(res,'u',app_private.st_rs_keymap_upsert(db->'u',cl->'u',vp||sids,sp||sids));
   end if;
   if k='newActionKidsV1' then
    res := app_private.st_rs_put(res,'daily',app_private.st_rs_keymap_upsert(db->'daily',cl->'daily',vp,sp));
    return app_private.st_rs_put(res,'grades',app_private.st_rs_part_merge(db->'grades',cl->'grades','group',cg,null,null,ng));
   end if;
   if k='newActionStudentWorksV1' then return app_private.st_rs_put(res,'items',app_private.st_rs_part_merge(db->'items',cl->'items','group',cg,null,null,ng)); end if;
   if k='newActionStudentOutcomesV1' then
    res := app_private.st_rs_put(res,'finalExams',app_private.st_rs_part_merge(db->'finalExams',cl->'finalExams','group',cg,null,null,ng));
    return app_private.st_rs_put(res,'examRating',app_private.st_rs_part_merge(db->'examRating',cl->'examRating','group',cg,null,null,ng));
   end if;
   if k='newActionNoticesV1' then return app_private.st_rs_put(res,'items',app_private.st_rs_part_merge(db->'items',cl->'items','group',cg,'teacher',array[nm],ng)); end if;
  end if;
  return cl;
 end if;
 if m='branch' then
  if k='newActionDirectorSharedV1' then return app_private.st_ds_merge_branch(db,cl,b,reals); end if;
  if k='newActionFinanceMockV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object(
    'payments',app_private.st_brarr_merge(db->'payments',cl->'payments',b,reals,true),'expenses',app_private.st_brarr_merge(db->'expenses',cl->'expenses',b,reals,true),
    'debts',app_private.st_brarr_merge(db->'debts',cl->'debts',b,reals,true),'payroll',app_private.st_brarr_merge(db->'payroll',cl->'payroll',b,reals,true));
  elsif k='newActionDirectorLeadsDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('leads',app_private.st_brarr_merge_add(db->'leads',cl->'leads',b,reals),'deleted',app_private.st_brarr_merge(db->'deleted',cl->'deleted',b,reals,true));
  elsif k='newActionStaffRegistryV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('list',app_private.st_brarr_merge(db->'list',cl->'list',b,reals,false),'history',app_private.st_brarr_merge(db->'history',cl->'history',b,reals,true));
  elsif k='newActionDirectorSettingsDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('rooms',app_private.st_brarr_merge(db->'rooms',cl->'rooms',b,reals,true),'holidays',app_private.st_brarr_merge(db->'holidays',cl->'holidays',b,reals,true),
    'branchCourses',app_private.st_brmap_merge(db->'branchCourses',cl->'branchCourses',b,reals),'branchGeo',app_private.st_brmap_merge(db->'branchGeo',cl->'branchGeo',b,reals));
  elsif k='newActionPayrollDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('approvals',app_private.st_brarr_merge(db->'approvals',cl->'approvals',b,reals,true));
  elsif k in ('newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1') then
   sc := app_private.st_ds_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),b,reals);
   vp := array(select jsonb_array_elements_text(sc->'vp'));
   if k='newActionStudentLedgerV1' then out := coalesce(db,'{}') || cl || jsonb_build_object('by',app_private.st_keymap_merge(db->'by',cl->'by',vp));
   elsif k='newActionStudentAppV1' then out := coalesce(db,'{}') || cl || jsonb_build_object('u',app_private.st_keymap_merge(db->'u',cl->'u',vp));
   else out := app_private.st_keymap_merge(db,cl,array(select x from jsonb_object_keys(coalesce(db,'{}') || coalesce(cl,'{}')) x where split_part(x,'|',2) = any(vp)));
   end if;
  elsif k='newActionAttendanceV2' then
   select coalesce(array_agg(left(x->>'id',8)),'{}') into sids from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
    where s.key='newActionStaffRegistryV1' and app_private.st_brvis(x,b,reals);
   out := coalesce(db,'{}') || cl || jsonb_build_object(
    'records',app_private.st_keymap_merge(db->'records',cl->'records',array(select x from jsonb_object_keys(coalesce(db->'records','{}') || coalesce(cl->'records','{}')) x where split_part(x,'|',1) = any(sids))),
    'schedules',app_private.st_keymap_merge(db->'schedules',cl->'schedules',sids));
  end if;
 end if;
 if k='newActionStaffRegistryV1' and jsonb_typeof(out->'list')='array' then
  out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
    from jsonb_array_elements(out->'list') with ordinality t(x,o)
    left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  if not (m='branch' and c->>'r'='manager') then
   out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when d.found then (x - 'pin') || coalesce(d.pin,'{}') else x - 'pin' end order by o),'[]')
     from jsonb_array_elements(out->'list') with ordinality t(x,o)
     left join lateral (select true found, case when y ? 'pin' then jsonb_build_object('pin',y->'pin') end pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  end if;
 end if;
 return out;
end $function$;

-- 6) Kalitni butunlay o'chirish: faqat direktor/super_admin va filial (menejer/admin)
CREATE OR REPLACE FUNCTION public.state_del(p_key text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
begin
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if p_key = 'newActionContentV1' and auth.uid() is not null then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (app_private.st_ctx()->>'mode') not in ('full','branch') then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (app_private.st_ctx()->>'mode')<>'full' and p_key in ('newActionDirectorSharedV1','newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1',
   'newActionDirectorSettingsDemoV1','newActionPayrollDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1','newActionAttendanceV2') then
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 delete from app_private.app_state_store where key=p_key;
end $function$;

-- 7) App_state dan tashqari yo'llar: reyting ro'yxati, xodimlar ro'yxati va zaxira (relatsion) jadvallar
--    mobilografga berilmaydi; supporter reyting ro'yxatidan faqat o'z filialini ko'radi.
CREATE OR REPLACE FUNCTION public.rating_board(p_month text)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare me text; rl text; bn text;
begin
 if p_month is null or p_month !~ '^[0-9]{4}-[0-9]{2}$' then raise exception 'oy noto''g''ri'; end if;
 select p.role::text, lower(btrim(b.name)) into rl, bn from public.profiles p left join public.branches b on b.id=p.branch_id where p.id=(select auth.uid()) and p.active;
 if rl is null or rl='marketing' then raise exception 'ruxsat yo''q'; end if;
 begin me := app_private.student_pid()::text; exception when others then me := null; end;
 return (select coalesce(jsonb_agg(jsonb_build_object('name',r.name,'group',r.grp,'branch',r.branch,'teacher',r.teacher,'dir',r.direction,'pts',r.pts,'me',(me is not null and r.pid=me)) order by r.pts desc, r.name),'[]'::jsonb)
   from app_private.rating_rows(p_month) r
   where rl<>'supporter' or (bn is not null and lower(btrim(coalesce(r.branch,'')))=bn));
end $function$;

CREATE OR REPLACE FUNCTION public.rating_stamp()
 RETURNS text
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare ok boolean;
begin
 select true into ok from public.profiles where id=(select auth.uid()) and active and role::text<>'marketing';
 if not coalesce(ok,false) then raise exception 'ruxsat yo''q'; end if;
 return (select coalesce(string_agg(s.key||':'||s.version, ',' order by s.key),'')
           from app_private.app_state_store s
          where s.key in ('newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1','newActionStudentWorksV1','newActionDirectorSharedV1'));
end $function$;

CREATE OR REPLACE FUNCTION public.staff_directory()
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare d jsonb;
begin
 if app_private.current_role() is null or app_private.current_role() in ('student','marketing') then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 select data into d from app_private.app_state_store where key='newActionStaffRegistryV1';
 if d is null then return null; end if;
 return jsonb_set(d,'{list}',coalesce((select jsonb_agg(x - 'pin') from jsonb_array_elements(d->'list') x),'[]'::jsonb)) - 'history';
end $function$;

CREATE OR REPLACE FUNCTION app_private.staff_for(b uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$ select coalesce(app_private.current_role() in ('branch_admin','manager','admin') and (app_private.current_branch() is null or app_private.current_branch()=b),false) $function$;

CREATE OR REPLACE FUNCTION app_private.office_for(b uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$ select coalesce(app_private.current_role() in ('branch_admin','manager','admin') and (app_private.current_branch() is null or app_private.current_branch()=b),false) $function$;

revoke all on function app_private.st_rs_scope(jsonb,jsonb),
 app_private.st_rs_part_view(jsonb,text,text[],text,text[]),
 app_private.st_rs_ident(jsonb),
 app_private.st_rs_part_merge(jsonb,jsonb,text,text[],text,text[],text[]),
 app_private.st_rs_deep(jsonb,jsonb),
 app_private.st_rs_keymap_upsert(jsonb,jsonb,text[],text[]),
 app_private.st_rs_own_records(jsonb,text),
 app_private.st_rs_tasks_view(jsonb,text),
 app_private.st_rs_tasks_merge(jsonb,jsonb,text),
 app_private.st_rs_ds_view(jsonb,jsonb,boolean),
 app_private.st_rs_put(jsonb,text,jsonb) from public, anon, authenticated;
commit;
