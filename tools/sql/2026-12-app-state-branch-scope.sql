-- ============================================================================
-- app_state: filial / rol bo'yicha server tomonda cheklash
--  * Jadval app_private.app_state_store ga ko'chadi; public.app_state endi
--    rolga qarab filtrlangan ko'rinish (view). Klientlar o'zgarmaydi.
--  * state_put kelgan ma'lumotni ruxsat doirasida DB dagisi bilan birlashtiradi.
--  * Menejer/admin: o'z filiali to'liq; boshqa filialni ko'radi (guruh, o'quvchi,
--    lid, tushum summasi) va unga faqat yangi o'quvchi/lid qo'sha oladi.
--  * Xodim PIN'lari faqat direktor va o'z filiali menejeriga ko'rinadi.
--  * O'qituvchi faqat o'z guruhlari (baho/ball, modul/skill) ni yoza oladi.
-- ============================================================================
begin;

-- 1) Jadvalni yashirin sxemaga ko'chirish
alter table public.app_state set schema app_private;
alter table app_private.app_state rename to app_state_store;
revoke all on app_private.app_state_store from anon, authenticated;

-- 2) Kontekst: kim so'rayapti
create or replace function app_private.st_ctx() returns jsonb
language plpgsql stable security definer set search_path to '' as $$
declare jr text := coalesce(current_setting('request.jwt.claims',true),'')::text; cr text; r text; bid uuid; nm text; bn text;
begin
 cr := case when jr='' then null else (jr::jsonb)->>'role' end;
 -- JWT'siz (SQL konsol, cron) yoki service_role: to'liq
 if cr is null or cr not in ('anon','authenticated') then return '{"mode":"full"}'; end if;
 select p.role::text, p.branch_id, p.full_name into r, bid, nm from public.profiles p where p.id=(select auth.uid()) and p.active;
 if r is null then return '{"mode":"none"}'; end if;
 if r='super_admin' then return '{"mode":"full"}'; end if;
 if r='teacher' then return jsonb_build_object('mode','teacher','t',lower(btrim(coalesce(nm,'')))); end if;
 if r in ('manager','branch_admin','admin') and bid is not null then
  select lower(btrim(b.name)) into bn from public.branches b where b.id=bid;
  if bn is not null then return jsonb_build_object('mode','branch','r',r,'b',bn,'reals',(select coalesce(jsonb_agg(lower(btrim(name))),'[]'::jsonb) from public.branches)); end if;
 end if;
 return '{"mode":"staff"}';  -- boshqa xodimlar: ma'lumot to'liq, lekin PIN'larsiz
end $$;

create or replace function app_private.st_can_read(k text) returns boolean
language sql stable security definer set search_path to '' as $$
 select case when (app_private.st_ctx()->>'mode')='full' then true else app_private.state_can(k,false) end $$;

-- 3) Umumiy massiv birlashtirish
--  db/cl: massivlar; dbvis: db elementi foydalanuvchiga ko'rinadimi; clok: mijoz elementi yozishga ruxsatmi
--  can_add/can_del: yangi qo'shish / ko'rinadiganini o'chirish; allow: faqat shu maydonlar o'zgaradi (null = hammasi)
create or replace function app_private.st_merge(db jsonb, cl jsonb, dbvis boolean[], clok boolean[], can_add boolean, can_del boolean, allow text[], idf text default 'id')
returns jsonb language plpgsql immutable set search_path to '' as $$
declare out jsonb[] := '{}'; i int; n int; x jsonb; r jsonb; cm jsonb; dbids jsonb; keep jsonb;
begin
 db := case when jsonb_typeof(db)='array' then db else '[]'::jsonb end;
 cl := case when jsonb_typeof(cl)='array' then cl else '[]'::jsonb end;
 select coalesce(jsonb_object_agg(e->>idf, jsonb_build_object('e',e,'ok',coalesce(clok[o::int],false))),'{}') into cm
   from jsonb_array_elements(cl) with ordinality t(e,o) where e->>idf is not null;
 select coalesce(jsonb_object_agg(e->>idf, true),'{}') into dbids from jsonb_array_elements(db) e where e->>idf is not null;
 n := jsonb_array_length(db);
 for i in 0..n-1 loop
  x := db->i;
  if not coalesce(dbvis[i+1],false) then out := out || x; continue; end if;
  if x->>idf is null then
   if not can_del then out := out || x; end if;   -- id'siz: mijoznikilar pastda qo'shiladi
   continue;
  end if;
  r := cm->(x->>idf);
  if r is null then
   if not can_del then out := out || x; end if;
  elsif not (r->>'ok')::boolean then out := out || x;
  elsif allow is null then out := out || (r->'e');
  else
   select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) into keep from jsonb_each(r->'e') t(k,v) where k = any(allow);
   out := out || ((x - allow) || keep);
  end if;
 end loop;
 if can_add then
  out := out || coalesce((select array_agg(e order by o) from jsonb_array_elements(cl) with ordinality t(e,o)
     where coalesce(clok[o::int],false) and (e->>idf is null or not (dbids ? (e->>idf)))),'{}');
 end if;
 return coalesce(to_jsonb(out),'[]'::jsonb);
end $$;

-- filial maydoni bo'yicha massiv: o'z filiali + umumiy (filial bo'lmagan) yozuvlar ko'rinadi
create or replace function app_private.st_brvis(item jsonb, b text, reals jsonb) returns boolean
language sql immutable set search_path to '' as $$
 select lower(btrim(coalesce(item->>'branch','')))=b or not (reals ? lower(btrim(coalesce(item->>'branch','')))) $$;
create or replace function app_private.st_brarr_view(arr jsonb, b text, reals jsonb) returns jsonb
language sql immutable set search_path to '' as $$
 select case when jsonb_typeof(arr)<>'array' then arr else
  coalesce((select jsonb_agg(e order by o) from jsonb_array_elements(arr) with ordinality t(e,o) where app_private.st_brvis(e,b,reals)),'[]'::jsonb) end $$;
-- common_rw: umumiy yozuvlarni filial foydalanuvchisi o'zgartira oladimi
create or replace function app_private.st_brarr_merge(db jsonb, cl jsonb, b text, reals jsonb, common_rw boolean, idf text default 'id') returns jsonb
language sql immutable set search_path to '' as $$
 select app_private.st_merge(db, cl,
  (select coalesce(array_agg(app_private.st_brvis(e,b,reals) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(db)='array' then db else '[]' end) with ordinality t(e,o)),
  (select coalesce(array_agg(lower(btrim(coalesce(e->>'branch','')))=b or (common_rw and not (reals ? lower(btrim(coalesce(e->>'branch',''))))) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(cl)='array' then cl else '[]' end) with ordinality t(e,o)),
  true, true, null, idf) $$;
-- add_any: boshqa filial yozuvlari faqat o'qiladi, lekin har qanday filialga YANGI yozuv qo'shish mumkin
create or replace function app_private.st_brarr_merge_add(db jsonb, cl jsonb, b text, reals jsonb, idf text default 'id') returns jsonb
language sql immutable set search_path to '' as $$
 select app_private.st_merge(db, cl,
  (select coalesce(array_agg(app_private.st_brvis(e,b,reals) order by o),'{}') from jsonb_array_elements(case when jsonb_typeof(db)='array' then db else '[]' end) with ordinality t(e,o)),
  (select coalesce(array_agg(app_private.st_brvis(e,b,reals)
     or not exists(select 1 from jsonb_array_elements(case when jsonb_typeof(db)='array' then db else '[]' end) d where d->>idf = e->>idf) order by o),'{}')
     from jsonb_array_elements(case when jsonb_typeof(cl)='array' then cl else '[]' end) with ordinality t(e,o)),
  true, true, null, idf) $$;
-- filial nomi kalit bo'lgan obyekt (branchCourses, branchGeo)
create or replace function app_private.st_brmap_view(m jsonb, b text, reals jsonb) returns jsonb
language sql immutable set search_path to '' as $$
 select case when jsonb_typeof(m)<>'object' then m else
  (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(m) t(k,v) where lower(btrim(k))=b or not (reals ? lower(btrim(k)))) end $$;
create or replace function app_private.st_brmap_merge(db jsonb, cl jsonb, b text, reals jsonb) returns jsonb
language sql immutable set search_path to '' as $$
 select (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(db)='object' then db else '{}' end) t(k,v) where lower(btrim(k))<>b)
  || (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(cl)='object' then cl else '{}' end) t(k,v) where lower(btrim(k))=b) $$;
-- id bo'yicha obyekt (kalit -> qiymat): faqat ko'rinadigan kalitlar o'qiladi/yoziladi
create or replace function app_private.st_keymap_view(m jsonb, ok text[]) returns jsonb
language sql immutable set search_path to '' as $$
 select case when jsonb_typeof(m)<>'object' then m else
  (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(m) t(k,v) where k = any(ok)) end $$;
create or replace function app_private.st_keymap_merge(db jsonb, cl jsonb, ok text[]) returns jsonb
language sql immutable set search_path to '' as $$
 select (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(db)='object' then db else '{}' end) t(k,v) where not (k = any(ok)))
  || (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(cl)='object' then cl else '{}' end) t(k,v) where k = any(ok)) $$;

-- 4) DirectorShared: filialga ko'rinadigan guruh / yozilish / odam / hodisa
create or replace function app_private.st_ds_scope(ds jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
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
end $$;
create or replace function app_private.st_ev_vis(ev jsonb, b text, reals jsonb, sc jsonb) returns boolean
language sql immutable set search_path to '' as $$
 select case
  when coalesce(ev->>'branch','')<>'' and (reals ? lower(btrim(ev->>'branch'))) then lower(btrim(ev->>'branch'))=b
  when coalesce(ev->>'group','')<>'' and (sc->'hg') ? (ev->>'group') then false
  when coalesce(ev->>'group','')<>'' and (sc->'vg') ? (ev->>'group') then true
  when coalesce(ev->>'enrollmentId','')<>'' then (sc->'ve') ? (ev->>'enrollmentId')
  when coalesce(ev->>'personId','')<>'' then (sc->'vp') ? (ev->>'personId')
  else true end $$;

create or replace function app_private.st_ds_view(ds jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare sc jsonb := app_private.st_ds_scope(ds,b,reals);
begin
 return ds || jsonb_build_object(
  -- guruhlar va o'quvchilar hammasi ko'rinadi; boshqa filialda balans/chegirma va PIN yashiriladi
  'groups',coalesce(ds->'groups','[]'),
  'enrollments',(select coalesce(jsonb_agg(case when (sc->'ve') ? (e->>'id') then e else e - array['balance','payPromise','payPromiseBy','discount','discountNote','payments'] end order by o),'[]')
     from jsonb_array_elements(coalesce(ds->'enrollments','[]')) with ordinality t(e,o)),
  'people',(select coalesce(jsonb_agg(case when (sc->'vp') ? (p->>'id') then p else p - 'pin' end order by o),'[]') from jsonb_array_elements(coalesce(ds->'people','[]')) with ordinality t(p,o)),
  'events',(select coalesce(jsonb_agg(v order by o),'[]') from jsonb_array_elements(coalesce(ds->'events','[]')) with ordinality t(v,o) where app_private.st_ev_vis(v,b,reals,sc)));
end $$;

create or replace function app_private.st_ds_merge_branch(db jsonb, cl jsonb, b text, reals jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare sc jsonb; g jsonb; e jsonb; p jsonb; v jsonb; vg_new text[]; hg text[]; allg text[]; dbe text[]; dbv text[];
begin
 db := coalesce(db,'{}'); sc := app_private.st_ds_scope(db,b,reals);
 select array(select jsonb_array_elements_text(sc->'hg')) into hg;
 -- guruhlar: faqat o'z filiali; boshqa filialga o'tkazib bo'lmaydi
 g := app_private.st_brarr_merge(db->'groups', cl->'groups', b, reals, false, 'name');
 select coalesce(array_agg(x->>'name'),'{}') into vg_new from jsonb_array_elements(g) x where app_private.st_brvis(x,b,reals);
 select coalesce(array_agg(x->>'name'),'{}') into allg from jsonb_array_elements(g) x;
 select coalesce(array_agg(x->>'id'),'{}') into dbe from jsonb_array_elements(coalesce(db->'enrollments','[]')) x where x->>'id' is not null;
 -- yozilishlar: o'z filialida to'liq; boshqa filial guruhiga faqat YANGI yozilish (balanssiz)
 e := app_private.st_merge(db->'enrollments', cl->'enrollments',
   (select coalesce(array_agg((sc->'ve') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'enrollments','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(case when x->>'id' = any(dbe) then x->>'group' = any(vg_new) else x->>'group' = any(allg) end order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'enrollments')='array' then cl->'enrollments' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 e := (select coalesce(jsonb_agg(case when not (x->>'id' = any(dbe)) and not (x->>'group' = any(vg_new))
          then (x - array['payPromise','payPromiseBy','discount','discountNote','payments']) || '{"balance":0}' else x end order by o),'[]')
       from jsonb_array_elements(e) with ordinality t(x,o));
 -- odamlar: ko'rinadiganlar o'zgaradi; boshqa filialdagi odamni ko'ra/o'zgartira olmaydi
 p := app_private.st_merge(db->'people', cl->'people',
   (select coalesce(array_agg((sc->'vp') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(true),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'people')='array' then cl->'people' else '[]' end)),
   true, true, null);
 -- boshqa filialda hali yozilishi bor odam o'chirilmaydi
 p := p || coalesce((select jsonb_agg(x) from jsonb_array_elements(coalesce(db->'people','[]')) x
   where not exists(select 1 from jsonb_array_elements(p) y where y->>'id'=x->>'id')
     and exists(select 1 from jsonb_array_elements(e) z where z->>'personId'=x->>'id')),'[]');
 -- PIN mijozda bo'lmasa, DB dagisi saqlanadi
 p := (select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
   from jsonb_array_elements(p) with ordinality t(x,o)
   left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'people','[]')) y where y->>'id'=x->>'id' limit 1) d on true);
 -- hodisalar: o'z doirasida to'liq; boshqa filial uchun faqat yangi hodisa
 select coalesce(array_agg(x->>'id'),'{}') into dbv from jsonb_array_elements(coalesce(db->'events','[]')) x where x->>'id' is not null;
 v := app_private.st_merge(db->'events', cl->'events',
   (select coalesce(array_agg(app_private.st_ev_vis(x,b,reals,sc) order by o),'{}') from jsonb_array_elements(coalesce(db->'events','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(not (x->>'id' = any(dbv)) or not ((coalesce(x->>'branch','')<>'' and (reals ? lower(btrim(x->>'branch'))) and lower(btrim(x->>'branch'))<>b) or (coalesce(x->>'group','')<>'' and x->>'group' = any(hg))) order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'events')='array' then cl->'events' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 return db || (coalesce(cl,'{}') - 'groups' - 'enrollments' - 'people' - 'events')
   || jsonb_build_object('groups',g,'enrollments',e,'people',p,'events',v);
end $$;

-- o'qituvchi: faqat o'z guruhlari; guruhda modul/skill, yozilishda baho/ball; odamlar va balanslar o'zgarmaydi
create or replace function app_private.st_ds_merge_teacher(db jsonb, cl jsonb, t text) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare tg text[]; g jsonb; e jsonb; v jsonb;
begin
 db := coalesce(db,'{}');
 select coalesce(array_agg(x->>'name'),'{}') into tg from jsonb_array_elements(coalesce(db->'groups','[]')) x where lower(btrim(coalesce(x->>'teacher','')))=t and t<>'';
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
end $$;

-- 5) O'qish ko'rinishi
create or replace function app_private.state_view(k text, d jsonb) returns jsonb
language plpgsql stable security definer set search_path to '' as $$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; vg text[]; sids text[];
begin
 if m='full' or d is null then return d; end if;
 -- PIN: direktor hammasini, filial menejeri faqat o'z filiali xodimlarini ko'radi
 if k='newActionStaffRegistryV1' and jsonb_typeof(d->'list')='array' then
  d := jsonb_set(d,'{list}',(select coalesce(jsonb_agg(case when m='branch' and c->>'r'='manager' and lower(btrim(coalesce(x->>'branch','')))=b then x else x - 'pin' end order by o),'[]')
    from jsonb_array_elements(d->'list') with ordinality t(x,o)));
 end if;
 if m='teacher' then
  if k='newActionDirectorSharedV1' and jsonb_typeof(d->'people')='array' then
   d := jsonb_set(d,'{people}',(select coalesce(jsonb_agg(x - 'pin' order by o),'[]') from jsonb_array_elements(d->'people') with ordinality t(x,o)));
  end if;
  return d;
 end if;
 if m<>'branch' then return d; end if;
 if k='newActionDirectorSharedV1' then return app_private.st_ds_view(d,b,reals); end if;
 if k='newActionFinanceMockV1' then
  -- boshqa filial to'lovlaridan faqat summa/sana (bosh sahifa tushumi va grafik uchun)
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
end $$;

-- 6) Yozishda birlashtirish
create or replace function app_private.state_merge(k text, db jsonb, cl jsonb) returns jsonb
language plpgsql stable security definer set search_path to '' as $$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; sids text[]; out jsonb;
begin
 if m='full' then return cl; end if;
 out := cl;
 if m='teacher' then
  if k='newActionDirectorSharedV1' then return app_private.st_ds_merge_teacher(db,cl,c->>'t'); end if;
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
 -- Xodim PIN'i: mijozda bo'lmasa DB dagisi saqlanadi (PIN mijozga ko'rsatilmaydi)
 if k='newActionStaffRegistryV1' and jsonb_typeof(out->'list')='array' then
  out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
    from jsonb_array_elements(out->'list') with ordinality t(x,o)
    left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  -- PIN'ni faqat direktor va filial menejeri (o'z filiali xodimiga) o'zgartira oladi
  if not (m='branch' and c->>'r'='manager') then
   out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when d.found then (x - 'pin') || coalesce(d.pin,'{}') else x - 'pin' end order by o),'[]')
     from jsonb_array_elements(out->'list') with ordinality t(x,o)
     left join lateral (select true found, case when y ? 'pin' then jsonb_build_object('pin',y->'pin') end pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  end if;
 end if;
 return out;
end $$;

-- 7) Ko'rinish (eski klientlar o'zgarmasdan ishlaydi)
create view public.app_state with (security_barrier=true) as
 select s.key, app_private.state_view(s.key, s.data) as data, s.version, s.updated_at, s.updated_by
 from app_private.app_state_store s where app_private.st_can_read(s.key);
revoke all on public.app_state from anon, authenticated;
grant select on public.app_state to authenticated;
grant all on public.app_state to service_role;
-- SQL konsoldan / service_role'dan to'g'ridan-to'g'ri o'zgartirish (eski skriptlar uchun)
create or replace function app_private.app_state_view_dml() returns trigger language plpgsql set search_path to '' as $$
begin
 if (app_private.st_ctx()->>'mode')<>'full' then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if tg_op='INSERT' then
  insert into app_private.app_state_store(key,data,version,updated_at,updated_by) values(new.key,new.data,coalesce(new.version,1),coalesce(new.updated_at,now()),new.updated_by)
   returning key,data,version,updated_at,updated_by into new.key,new.data,new.version,new.updated_at,new.updated_by;
  return new;
 elsif tg_op='UPDATE' then
  update app_private.app_state_store set key=new.key,data=new.data,version=new.version,updated_at=new.updated_at,updated_by=new.updated_by where key=old.key
   returning key,data,version,updated_at,updated_by into new.key,new.data,new.version,new.updated_at,new.updated_by;
  return new;
 else
  delete from app_private.app_state_store where key=old.key; return old;
 end if;
end $$;
create trigger app_state_view_dml instead of insert or update or delete on public.app_state for each row execute function app_private.app_state_view_dml();

-- 8) state_put / state_del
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
 nd := app_private.state_merge(p_key,curdata,p_data);
 update app_private.app_state_store set data=nd, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;
create or replace function public.state_del(p_key text) returns void
language plpgsql security definer set search_path to '' as $function$
begin
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (app_private.st_ctx()->>'mode')<>'full' and p_key in ('newActionDirectorSharedV1','newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1',
   'newActionDirectorSettingsDemoV1','newActionPayrollDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1','newActionAttendanceV2') then
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 delete from app_private.app_state_store where key=p_key;
end $function$;

-- 9) app_state'ga murojaat qiluvchi boshqa funksiyalarni yangi jadvalga yo'naltirish
do $$
declare r record; def text;
begin
 for r in select p.oid from pg_proc p join pg_namespace n on n.oid=p.pronamespace
   where n.nspname in ('public','app_private') and p.prokind='f'
     and p.proname not in ('state_put','state_del','state_view','state_merge','app_state_view_dml','st_can_read')
     and p.prosrc ~ '\mapp_state\M'
 loop
  def := pg_get_functiondef(r.oid);
  def := regexp_replace(def, 'public\.app_state\M', 'app_private.app_state_store', 'g');
  def := regexp_replace(def, '(?<![''\w.])app_state\M', 'app_private.app_state_store', 'g');
  execute def;
 end loop;
end $$;

-- funksiyalarni faqat server ichida ishlatish
revoke all on function app_private.st_ctx(), app_private.state_view(text,jsonb), app_private.state_merge(text,jsonb,jsonb), app_private.st_can_read(text) from public, anon;
grant execute on function app_private.st_ctx(), app_private.state_view(text,jsonb), app_private.st_can_read(text) to authenticated, service_role;

-- 10) Klientlar yangi (filtrlangan) ko'rinishni darhol olishi uchun versiyani oshirish
update app_private.app_state_store set version=version+1, updated_at=now()
 where key in ('newActionDirectorSharedV1','newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1','newActionDirectorSettingsDemoV1',
  'newActionPayrollDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1','newActionAttendanceV2');

notify pgrst, 'reload schema';
commit;
