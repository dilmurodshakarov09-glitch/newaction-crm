-- To'lov kartasi (Dilmurod, 2027-01-01): o'quvchi «Mening balansim»da filial kartasini ko'radi va nusxalaydi.
-- Kartani FAQAT direktor (super_admin) yozadi: almashtirilgan karta pulni boshqa odamga yuboradi. Har o'zgarish pay_card_log'da qoladi.
-- app_state'da emas (u yerda menejer/admin yozish huquqiga ega) — alohida jadval, faqat shu 3 funksiya orqali.
-- Faqat yangi narsalar: mavjud jadval/funksiyalar o'zgarmaydi. Qaytarish: 2027-01-pay-card.rollback.sql. Test: python3 tests/db/pay_card_test.py
create table if not exists app_private.pay_cards(
 branch text primary key, num text not null default '' check (num ~ '^([0-9]{16})?$'), holder text not null default '',
 updated_at timestamptz not null default now(), updated_by uuid, by_name text not null default '');
create table if not exists app_private.pay_card_log(
 id bigint generated always as identity primary key, at timestamptz not null default now(), by_uid uuid, by_name text not null default '',
 branch text not null, old_num text not null default '', old_holder text not null default '', new_num text not null default '', new_holder text not null default '');
alter table app_private.pay_cards enable row level security; alter table app_private.pay_card_log enable row level security;
revoke all on app_private.pay_cards, app_private.pay_card_log from public, anon, authenticated;

-- Direktor: hamma filial kartasi va oxirgi 20 ta o'zgarish
create or replace function public.pay_cards_get() returns jsonb language plpgsql stable security definer set search_path to ''
as $function$
begin
 if app_private.current_role() is distinct from 'super_admin' then raise exception 'To‘lov kartasini faqat direktor boshqaradi.' using errcode='42501'; end if;
 return jsonb_build_object(
  'cards',(select coalesce(jsonb_agg(jsonb_build_object('branch',lower(btrim(b.name)),'num',coalesce(c.num,''),'holder',coalesce(c.holder,''),'at',c.updated_at,'by',coalesce(c.by_name,'')) order by b.name desc),'[]'::jsonb)
           from public.branches b left join app_private.pay_cards c on c.branch=lower(btrim(b.name))),
  'log',(select coalesce(jsonb_agg(jsonb_build_object('branch',l.branch,'old',l.old_num,'new',l.new_num,'holder',l.new_holder,'by',l.by_name,'at',l.at) order by l.id desc),'[]'::jsonb)
         from (select * from app_private.pay_card_log order by id desc limit 20) l));
end $function$;

-- Direktor: kartani yozish/almashtirish; raqam bo'sh bo'lsa karta olib tashlanadi (o'quvchida chiqmaydi)
create or replace function public.pay_card_set(p_branch text, p_num text, p_holder text) returns jsonb language plpgsql security definer set search_path to ''
as $function$
declare br text := lower(btrim(coalesce(p_branch,''))); n text := regexp_replace(coalesce(p_num,''),'[[:space:]-]','','g');
 h text := btrim(regexp_replace(coalesce(p_holder,''),'[[:space:]]+',' ','g')); me uuid := (select auth.uid()); nm text; old record;
begin
 if app_private.current_role() is distinct from 'super_admin' then raise exception 'To‘lov kartasini faqat direktor boshqaradi.' using errcode='42501'; end if;
 if br='' or not exists(select 1 from public.branches b where lower(btrim(b.name))=br) then raise exception 'Filial topilmadi.'; end if;
 if n='' then h := '';
 else
  if n !~ '^[0-9]{16}$' then raise exception 'Karta raqami 16 ta raqamdan iborat bo‘lsin.'; end if;
  if h='' then raise exception 'Karta egasining ismini yozing.'; end if;
  if length(h)>60 then raise exception 'Karta egasining ismi 60 belgidan oshmasin.'; end if;
 end if;
 insert into app_private.pay_cards(branch) values(br) on conflict(branch) do nothing;
 select * into old from app_private.pay_cards where branch=br for update;
 if old.num is distinct from n or old.holder is distinct from h then
  select coalesce(p.full_name,'') into nm from public.profiles p where p.id=me;
  update app_private.pay_cards set num=n, holder=h, updated_at=now(), updated_by=me, by_name=coalesce(nm,'') where branch=br;
  insert into app_private.pay_card_log(by_uid,by_name,branch,old_num,old_holder,new_num,new_holder) values(me,coalesce(nm,''),br,old.num,old.holder,n,h);
 end if;
 return public.pay_cards_get();
end $function$;

-- O'quvchi: o'z filial(lar)i kartasi. Faol yozilishi bo'lmasa (masalan arxivdagi qarzdor) — oldingi guruhlari filiali
create or replace function public.pay_card_my() returns jsonb language sql stable security definer set search_path to ''
as $function$
 with en as materialized (
  select distinct lower(btrim(g->>'branch')) b, coalesce(e->>'status','') not in ('Arxiv','Bitirdi','Ko‘chirildi') act
  from app_private.app_state_store s,
   jsonb_array_elements(case when jsonb_typeof(s.data->'enrollments')='array' then s.data->'enrollments' else '[]'::jsonb end) e,
   jsonb_array_elements(case when jsonb_typeof(s.data->'groups')='array' then s.data->'groups' else '[]'::jsonb end) g
  where s.key='newActionDirectorSharedV1' and e->>'personId'=(select app_private.student_pid()) and g->>'name'=e->>'group')
 select coalesce(jsonb_agg(jsonb_build_object('branch',c.branch,'num',c.num,'holder',c.holder) order by c.branch),'[]'::jsonb)
 from app_private.pay_cards c
 where c.num<>'' and c.branch in (select b from en where act or not exists(select 1 from en where act))
$function$;

revoke all on function public.pay_cards_get(), public.pay_card_set(text,text,text), public.pay_card_my() from public, anon;
grant execute on function public.pay_cards_get(), public.pay_card_set(text,text,text), public.pay_card_my() to authenticated;
notify pgrst, 'reload schema';
