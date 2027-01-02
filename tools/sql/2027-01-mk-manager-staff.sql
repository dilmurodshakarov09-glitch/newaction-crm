-- 21-mikrorayon menejeri marketing xodimlarini (filiali «Markaz») tahrirlaydi va ularga parol qo'yadi (Dilmurod, 2027-01-02).
-- Faqat: ism, telefon, tug'ilgan kun, parol (va kirish versiyasi `v`). Rol, lavozim (FIX oylik shunga bog'langan), filial, holat o'zgarmaydi;
-- qo'shish va o'chirish yo'q. 26-mikrorayon menejeri, administratorlar va boshqa rollar uchun panelda hech narsa o'zgarmaydi.
-- Qoida bitta joyda: app_private.st_mk_mgr. Edge funksiya create-staff ham shuni public.mk_staff_can orqali so'raydi.
-- state_view / state_merge to'liq qayta yozilmaydi: kerakli bitta qatori almashtiriladi (qator topilmasa — xato beradi, hech narsa o'zgarmaydi).
-- Test: python3 tests/db/mk_manager_staff_test.py · qaytarish: 2027-01-mk-manager-staff.rollback.sql
begin;

create or replace function app_private.st_mk_mgr(c jsonb) returns boolean language sql immutable set search_path to '' as $$
 select coalesce(c->>'mode'='branch' and c->>'r'='manager' and c->>'b' in ('21-mikrorayon'),false) $$;

-- x — reestrdagi xodim yozuvi: shu menejer boshqara oladigan faol marketing xodimimi (filiali haqiqiy filial emas, ya'ni «Markaz»)
create or replace function app_private.st_mk_staff(x jsonb, c jsonb) returns boolean language sql immutable set search_path to '' as $$
 select coalesce(app_private.st_mk_mgr(c) and x->>'role' in ('Marketing xodimi','Marketing menejer') and x->>'status'='Faol'
  and not coalesce(c->'reals','[]'::jsonb) ? lower(btrim(coalesce(x->>'branch',''))),false) $$;

-- o — odatdagi birlashtirish natijasi, db — bazadagi reestr, cl — xodim yuborgan reestr. «Markaz» yozuvlari har doim bazadagisidan olinadi
-- (oldin filial xodimi yozuvning filialini o'zinikiga almashtirib yoki yozuvni tashlab yuborsa, u o'zgarar yoki o'chib ketar edi — panelda
-- bunday amal yo'q, faqat to'g'ridan-to'g'ri so'rovda), so'ng shu menejerga ruxsat etilgan maydonlargina qo'yiladi.
create or replace function app_private.st_mk_reg_merge(o jsonb, db jsonb, cl jsonb, c jsonb) returns jsonb language sql immutable set search_path to '' as $$
 select case when c->>'mode' is distinct from 'branch' or jsonb_typeof(o->'list') is distinct from 'array' or jsonb_typeof(db->'list') is distinct from 'array' then o
 else jsonb_set(o,'{list}',(
  with d as (select e, n, not coalesce(c->'reals','[]'::jsonb) ? lower(btrim(coalesce(e->>'branch',''))) hq from jsonb_array_elements(db->'list') with ordinality t(e,n))
  select coalesce(jsonb_agg(v order by p,n),'[]'::jsonb) from (
   select case when app_private.st_mk_staff(d.e,c) then d.e || coalesce((
     select (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(y) z(k,v) where
       (k='name' and jsonb_typeof(v)='string' and length(btrim(v#>>'{}')) between 2 and 100)
       or (k='phone' and jsonb_typeof(v)='string' and length(regexp_replace(v#>>'{}','\D','','g')) in (9,12))
       or (k='birth' and jsonb_typeof(v)='string' and v#>>'{}' ~ '^\d{4}-\d{2}-\d{2}$')
       or (k='pin' and (v='null'::jsonb or v#>>'{}' ~ '^\d{6}$'))
       or (k='v' and jsonb_typeof(v)='number'))
     from jsonb_array_elements(case when jsonb_typeof(cl->'list')='array' then cl->'list' else '[]'::jsonb end) y
     where jsonb_typeof(y)='object' and y->>'id'=d.e->>'id' limit 1),'{}'::jsonb) else d.e end v, d.n p, 0::bigint n
   from d where d.hq
   union all
   select i, coalesce((select min(d.n) from d where d.e->>'id'=i->>'id'),1000000000), n from jsonb_array_elements(o->'list') with ordinality t(i,n)
   where not exists (select 1 from d where d.hq and d.e->>'id'=i->>'id')) q)) end $$;

-- create-staff (chaqiruvchining o'z JWT'i bilan): ruxsat yo'q — null; bor — shu telefon faol marketing xodiminikimi va lavozimi
create or replace function public.mk_staff_can(p_phone text) returns jsonb language plpgsql stable security definer set search_path to '' as $$
declare c jsonb := app_private.st_ctx(); ph text := right(regexp_replace(coalesce(p_phone,''),'\D','','g'),9); pos text;
begin
 if not app_private.st_mk_mgr(c) then return null; end if;
 if length(ph)=9 then
  select coalesce(nullif(btrim(x->>'position'),''),x->>'role') into pos from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]'::jsonb)) x
   where s.key='newActionStaffRegistryV1' and app_private.st_mk_staff(x,c) and right(regexp_replace(coalesce(x->>'phone',''),'\D','','g'),9)=ph limit 1;
 end if;
 return jsonb_build_object('found',pos is not null,'position',pos);
end $$;

revoke all on function app_private.st_mk_mgr(jsonb), app_private.st_mk_staff(jsonb,jsonb), app_private.st_mk_reg_merge(jsonb,jsonb,jsonb,jsonb) from public, anon, authenticated;
revoke all on function public.mk_staff_can(text) from public, anon;
grant execute on function public.mk_staff_can(text) to authenticated;

do $do$
declare r record; d text;
begin
 for r in select * from (values
  -- hali bulut hisobiga yuborilmagan parol menejerning boshqa o'zgarishlari bilan birlashganda yo'qolmasin (o'z filiali xodimlaridagi kabi)
  ('app_private.state_view(text,jsonb)','lower(btrim(coalesce(x->>''branch'','''')))=b then x else x - ''pin'' end','(lower(btrim(coalesce(x->>''branch'','''')))=b or app_private.st_mk_staff(x,c)) then x else x - ''pin'' end'),
  ('app_private.state_merge(text,jsonb,jsonb)','''history'',app_private.st_brarr_merge(db->''history'',cl->''history'',b,reals,true));','''history'',app_private.st_brarr_merge(db->''history'',cl->''history'',b,reals,true)); out := app_private.st_mk_reg_merge(out,db,cl,c);')
 ) t(fn,old,new) loop
  d := pg_get_functiondef(r.fn::regprocedure);
  if position(r.new in d)>0 then continue; end if;
  if (length(d)-length(replace(d,r.old,'')))<>length(r.old) then raise exception '% kutilgan qator topilmadi', r.fn; end if;
  execute replace(d,r.old,r.new);
 end loop;
end $do$;
commit;
