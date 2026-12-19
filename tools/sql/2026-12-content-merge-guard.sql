-- ============================================================================
-- newActionContentV1 (darslar banki): eski yoki faqat standart darslardan (seed) qurilgan nusxa
-- serverdagi yangiroq/boyroq darsni bosmasin.
--
-- Hodisa (2026-12-19 07:30 UTC, v300 -> v301): direktor brauzerida bank yo'q edi (boshqa panel
-- umumiy localStorage'dan o'chirgan). Eski director.html standart darslarni bo'sh bankka yozdi,
-- ctGuard har darsga yangi _t qo'ydi va NASync 348 darsli bankni yubordi (3 204 972 bayt).
-- st_content_merge faqat _t ga qaragani uchun 22 ta Writing mavzusi va 7 ta Listening savollari
-- eski holatga qaytdi.
--
-- Yangi qoidalar (dars ikkala tomonda bo'lib, farq qilsa):
--  1) Mijoz _b yuborsa (o'zgartirgan nusxasining _t si — yangi director.html): _b >= serverdagi _t
--     bo'lsagina qabul qilinadi (ya'ni mijoz serverdagi joriy nusxani tahrirlagan).
--  2) _b yo'q (eski mijoz yoki noldan qurilgan bank): avvalgidek _t katta-teng bo'lishi VA
--     updatedAt qat'iy yangiroq bo'lishi kerak. Standart darslarning updatedAt'i eski — o'tmaydi.
--  3) Qabul qilingan darsda img bo'sh / qi kaliti yo'q bo'lsa — serverdagi rasm saqlanadi
--     (ilovada rasmni o'chiradigan tugma yo'q; tahrirlovchi ham eski qi/img'ni saqlaydi).
--  _b serverda saqlanmaydi. O'chirish (deleted) avvalgidek ishlaydi.
--
-- Operatorlar uchun: darsni SQL bilan o'zgartirsangiz updatedAt'ni ham yangilang
-- (format: to_char(now() at time zone 'utc','YYYY-MM-DD"T"HH24:MI')), aks holda eski mijozlar
-- o'sha darsga bir xil updatedAt bilan yozolmaydi (bu himoya), lekin siz ham buni ko'rmaysiz.
--
-- Qo'llashdan oldin: tools/sql/2026-12-content-merge-guard.rollback.sql tayyor; zaxira:
--   insert into app_private.state_backups(key,data,version,note,at)
--   select key,data,version,'before content-merge-guard deploy',now() from app_private.app_state_store where key='newActionContentV1';
-- Test: tests/content-merge/run.sh
-- Production'ga qo'llangan: 2026-12-19 (migratsiya content_merge_guard), egasi tasdig'i bilan; oldidan zaxira id 107.
-- ============================================================================

-- updatedAt'ni solishtirish uchun: '2026-12-14T11:04:12+00:00' / '2026-12-14 11:04' -> '2026-12-14 11:04'
create or replace function app_private.st_ct_upd(v jsonb) returns text
language sql immutable set search_path to '' as $$
 select left(replace(coalesce(v->>'updatedAt',''),'T',' '),16) $$;

-- bitta dars: d — serverdagi, c — mijozdan kelgan. Natija — saqlanadigan nusxa.
-- Qabul qilingan darsda img/qi bo'sh bo'lsa, serverdagi rasm qoladi.
create or replace function app_private.st_ct_pick(d jsonb, c jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare cc jsonb; dt numeric; ok boolean; q jsonb;
begin
 if c is null or jsonb_typeof(c) <> 'object' then return d; end if;
 cc := c - '_b';
 if d is null or jsonb_typeof(d) <> 'object' then return cc; end if;
 if cc = d then return d; end if;
 dt := case when jsonb_typeof(d->'_t') = 'number' then (d->>'_t')::numeric else 0 end;
 if jsonb_typeof(c->'_b') = 'number' then
  ok := (c->>'_b')::numeric >= dt;
 else
  ok := (case when jsonb_typeof(c->'_t') = 'number' then (c->>'_t')::numeric else 0 end) >= dt
        and app_private.st_ct_upd(c) > app_private.st_ct_upd(d);
 end if;
 if not ok then return d; end if;
 if coalesce(cc->>'img','') = '' and coalesce(d->>'img','') <> '' then
  cc := cc || jsonb_build_object('img', d->'img');
 end if;
 if jsonb_typeof(d->'qi') = 'object' then
  select coalesce(jsonb_object_agg(k, v), '{}') into q from (
    select k, v from jsonb_each(d->'qi') a(k,v) where coalesce(v#>>'{}','') <> ''
     and not (jsonb_typeof(cc->'qi') = 'object' and coalesce(cc->'qi'->>k,'') <> '')
    union all
    select k, v from jsonb_each(case when jsonb_typeof(cc->'qi') = 'object' then cc->'qi' else '{}' end) b(k,v)
     where coalesce(v#>>'{}','') <> '') t;
  if q <> '{}' then cc := cc || jsonb_build_object('qi', q); end if;
 end if;
 return cc;
end $$;

create or replace function app_private.st_content_merge(db jsonb, cl jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare di jsonb; ci jsonb; del jsonb; it jsonb;
begin
 if db is null then
  if jsonb_typeof(cl->'items') = 'object' then
   return jsonb_set(cl, '{items}', (select coalesce(jsonb_object_agg(k, case when jsonb_typeof(v)='object' then v - '_b' else v end), '{}') from jsonb_each(cl->'items') t(k,v)));
  end if;
  return cl;
 end if;
 di := case when jsonb_typeof(db->'items')='object' then db->'items' else '{}' end;
 ci := case when jsonb_typeof(cl->'items')='object' then cl->'items' else '{}' end;
 select coalesce(jsonb_object_agg(k, m),'{}') into del from (
   select k, max(case when jsonb_typeof(v)='number' then (v#>>'{}')::numeric else 0 end) m from (
     select * from jsonb_each(case when jsonb_typeof(db->'deleted')='object' then db->'deleted' else '{}' end)
     union all select * from jsonb_each(case when jsonb_typeof(cl->'deleted')='object' then cl->'deleted' else '{}' end)) u(k,v)
   group by k) t;
 select coalesce(jsonb_object_agg(k, v),'{}') into it from (
   select k, app_private.st_ct_pick(d, c) v
   from (select coalesce(a.k,b.k) k, a.v d, b.v c from jsonb_each(di) a(k,v) full join jsonb_each(ci) b(k,v) on a.k=b.k) x) y
  where v is not null and not (del ? k and (del->>k)::numeric >= coalesce((v->>'_t')::numeric,0));
 return db || cl || jsonb_build_object('items',it,'deleted',del,
   'seeded',(case when jsonb_typeof(db->'seeded')='object' then db->'seeded' else '{}' end) || (case when jsonb_typeof(cl->'seeded')='object' then cl->'seeded' else '{}' end));
end $$;

revoke all on function app_private.st_ct_upd(jsonb), app_private.st_ct_pick(jsonb,jsonb), app_private.st_content_merge(jsonb,jsonb) from public, anon, authenticated;
