-- Kirish urinishlari cheklovi (2026-12-22, Dilmurod qabul qilgan xavfsizlik rejasi, 4-band).
-- Sabab: Supabase Auth bitta IP'dan soatiga 1800 ta parol urinishiga ruxsat beradi, 4 raqamli PIN 5–6 soatda topiladi;
-- parol tekshiruviga ulanadigan tayyor "hook" esa faqat Teams/Enterprise tarifda.
-- Sahifa avval public.login_start(telefon, parol) ni chaqiradi: urinish sanaladi, parol shu yerda tekshiriladi.
-- 1-bosqich: login_start faqat sanaydi. 2-bosqich — select app_private.login_seal(true): auth.users'dagi parol o'rniga
-- tasodifiy kalit qo'yiladi (PIN'ning bcrypt xeshi login_secrets.hash'ga ko'chadi, hech kimning paroli o'zgarmaydi),
-- shundan keyin PIN bilan to'g'ridan-to'g'ri /auth/v1/token orqali kirib bo'lmaydi: kalitni faqat login_start beradi.
-- Parol qo'yadigan joylar (create-staff, set-student-pin, student-activate, updateUser) o'zgarmaydi: yangi parol
-- birinchi kirishda yoki 5 daqiqada bir ishlaydigan cron bilan yopiladi. Qaytarish: ...rollback.sql
create table if not exists app_private.login_secrets(uid uuid primary key, hash text not null, key text not null, auth_hash text not null, updated_at timestamptz not null default now());
create table if not exists app_private.login_attempts(id bigint generated always as identity primary key, phone text not null, ip text not null default '', ok boolean not null, pw text, at timestamptz not null default now());
create index if not exists login_attempts_phone on app_private.login_attempts(phone,at);
create index if not exists login_attempts_ip on app_private.login_attempts(ip,at);
create table if not exists app_private.login_cfg(one boolean primary key default true check(one), sealed boolean not null default false);
insert into app_private.login_cfg default values on conflict do nothing;
alter table app_private.login_secrets enable row level security;
alter table app_private.login_attempts enable row level security;
alter table app_private.login_cfg enable row level security;
revoke all on app_private.login_secrets, app_private.login_attempts, app_private.login_cfg from public, anon, authenticated;

-- bitta hisobni yopadi: PIN xeshi -> login_secrets, auth.users -> tasodifiy kalit. Kalitni qaytaradi.
create or replace function app_private.login_seal_one(p_uid uuid, p_hash text) returns text language plpgsql security definer set search_path to '' as $$
declare k text := encode(extensions.gen_random_bytes(24),'hex'); h text := extensions.crypt(k, extensions.gen_salt('bf',6));
begin
 update auth.users set encrypted_password=h where id=p_uid and encrypted_password=p_hash;
 if not found then return null; end if;
 insert into app_private.login_secrets(uid,hash,key,auth_hash) values(p_uid,p_hash,k,h)
  on conflict (uid) do update set hash=excluded.hash, key=excluded.key, auth_hash=excluded.auth_hash, updated_at=now();
 return k;
end $$;

-- p_on: true — 2-bosqichni yoqish; null — yoqilgan bo'lsa yopilmagan hisoblarni yopish (cron). Yopilganlar sonini qaytaradi.
create or replace function app_private.login_seal(p_on boolean default null) returns int language plpgsql security definer set search_path to '' as $$
declare n int := 0; u record;
begin
 if p_on is not null then update app_private.login_cfg set sealed=p_on; end if;
 if not (select sealed from app_private.login_cfg) then return 0; end if;
 for u in select a.id, a.encrypted_password p from auth.users a left join app_private.login_secrets s on s.uid=a.id
  where a.encrypted_password like '$2%' and s.auth_hash is distinct from a.encrypted_password loop
  if app_private.login_seal_one(u.id,u.p) is not null then n := n+1; end if;
 end loop;
 delete from app_private.login_secrets s where not exists(select 1 from auth.users a where a.id=s.uid);
 return n;
end $$;

create or replace function public.login_start(p_phone text, p_pin text) returns jsonb language plpgsql security definer set search_path to '' as $$
declare ph text := right(regexp_replace(coalesce(p_phone,''),'\D','','g'),9); v_ip text := ''; v_uid uuid; cur text; s app_private.login_secrets; is_sealed boolean; h text; fp text;
 known boolean; last_ok timestamptz; n15 int; n24 int; t5 timestamptz; tl timestamptz; until_ timestamptz; k text;
 bad constant text := 'Telefon raqami yoki parol noto‘g‘ri.';
begin
 if length(ph)<>9 or coalesce(p_pin,'')='' or length(p_pin)>64 then return jsonb_build_object('ok',false,'error',bad); end if;
 begin v_ip := coalesce(nullif(current_setting('request.headers',true),'')::jsonb->>'cf-connecting-ip',''); exception when others then v_ip := ''; end;
 perform pg_advisory_xact_lock(hashtextextended('login:'||ph,0)); -- bir vaqtda yuborilgan urinishlar ham navbat bilan sanaladi
 select id, encrypted_password into v_uid, cur from auth.users where email='998'||ph||'@accounts.newaction.invalid';
 if v_uid is null or cur is null or cur not like '$2%' then return jsonb_build_object('ok',false,'error',bad); end if;
 select * into s from app_private.login_secrets where uid=v_uid;
 is_sealed := s.auth_hash is not distinct from cur;
 h := case when is_sealed then s.hash else cur end;
 fp := md5(h); -- xatolar shu parolga nisbatan sanaladi: yangi parol berilsa hisob noldan
 -- "tanish joy" — shu telefon shu IP'dan oldin kirgan: begona joydan qilingan urinishlar egasini qulflamaydi
 select max(at) into last_ok from app_private.login_attempts where phone=ph and ip=v_ip and ok;
 known := last_ok is not null and v_ip<>'';
 with f as (select a.at from app_private.login_attempts a where a.phone=ph and not a.ok and a.pw=fp and a.at>now()-interval '24 hours'
   and case when known then a.ip=v_ip and a.at>last_ok
    else a.at>coalesce(case when v_ip='' then last_ok end,'-infinity') and (a.ip='' or not exists(select 1 from app_private.login_attempts o where o.phone=ph and o.ok and o.ip=a.ip)) end)
 select count(*) filter (where at>now()-interval '15 minutes'), count(*), (array_agg(at order by at desc))[5], max(at) into n15, n24, t5, tl from f;
 if n15>=5 then until_ := t5+interval '15 minutes'; end if;
 if n24>=20 then until_ := greatest(until_, tl+interval '1 hour'); end if;
 if v_ip<>'' and not known and (select count(*) from app_private.login_attempts where ip=v_ip and not ok and at>now()-interval '1 hour')>=100 then until_ := greatest(until_, now()+interval '1 hour'); end if;
 if until_>now() then
  return jsonb_build_object('ok',false,'locked',true,'error',format('Juda ko‘p xato urinish. %s daqiqadan keyin qayta urinib ko‘ring yoki administratordan yangi parol so‘rang.',ceil(extract(epoch from until_-now())/60)::int));
 end if;
 if extensions.crypt(p_pin,h) is distinct from h then
  insert into app_private.login_attempts(phone,ip,ok,pw) values(ph,v_ip,false,fp);
  return jsonb_build_object('ok',false,'error',bad);
 end if;
 insert into app_private.login_attempts(phone,ip,ok,pw) values(ph,v_ip,true,fp);
 delete from app_private.login_attempts where at<now()-interval '30 days';
 if is_sealed then k := s.key;
 elsif (select sealed from app_private.login_cfg) then k := app_private.login_seal_one(v_uid,cur); end if;
 return jsonb_strip_nulls(jsonb_build_object('ok',true,'key',k));
end $$;
revoke all on function app_private.login_seal_one(uuid,text), app_private.login_seal(boolean) from public, anon, authenticated;
revoke all on function public.login_start(text,text) from public;
grant execute on function public.login_start(text,text) to anon, authenticated;
do $$ begin
 if exists(select 1 from pg_namespace where nspname='cron') then perform cron.schedule('login-seal','*/5 * * * *','select app_private.login_seal()'); end if;
end $$;
