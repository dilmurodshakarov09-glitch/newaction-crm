-- O'quvchi paroli (Student App PIN) himoyasi (2026-12-22, Dilmurod: «admin yoki menejer parol bersa, u o'zgarmasin»).
-- Hodisa: 19-dekabrda berilgan 26 ta parol 21-dekabrda eskirgan nusxali panel saqlaganda CRM'da eskisiga qaytgan.
-- Endi amaldagi parol app_private.student_pins'da; newActionDirectorSharedV1 yozilganda people[].pin har doim shu jadvaldan olinadi.
-- Parol faqat student_pin_set() orqali (edge set-student-pin) almashadi. Qaytarish: ...rollback.sql
create table if not exists app_private.student_pins(pid text primary key, pin text not null, updated_at timestamptz not null default now(), updated_by uuid);
alter table app_private.student_pins enable row level security;
revoke all on app_private.student_pins from public, anon, authenticated;

create or replace function app_private.st_pin_guard() returns trigger language plpgsql security definer set search_path to '' as $$
begin
 if new.key <> 'newActionDirectorSharedV1' or jsonb_typeof(new.data->'people') is distinct from 'array' then return new; end if;
 -- birinchi marta berilgan parol (yangi o'quvchi) — ro'yxatga olinadi
 insert into app_private.student_pins(pid,pin,updated_by)
  select distinct on (x->>'id') x->>'id', x->>'pin', auth.uid() from jsonb_array_elements(new.data->'people') x
  where coalesce(x->>'id','')<>'' and coalesce(x->>'pin','')<>'' order by x->>'id'
  on conflict (pid) do nothing;
 -- berilgan parolni saqlash paytida hech kim o'zgartira olmaydi
 if exists(select 1 from jsonb_array_elements(new.data->'people') x join app_private.student_pins s on s.pid=x->>'id' where s.pin is distinct from x->>'pin') then
  new.data := jsonb_set(new.data,'{people}',(select jsonb_agg(case when s.pin is not null and s.pin is distinct from x->>'pin' then x||jsonb_build_object('pin',s.pin) else x end order by o)
   from jsonb_array_elements(new.data->'people') with ordinality t(x,o) left join app_private.student_pins s on s.pid=x->>'id'));
 end if;
 return new;
end $$;
revoke all on function app_private.st_pin_guard() from public, anon, authenticated;

-- Parolni ataylab almashtirish: CRM + o'quvchi hisobi bitta tranzaksiyada.
create or replace function public.student_pin_set(p_pin text, p_pid text default null, p_phone text default null) returns jsonb language plpgsql security definer set search_path to '' as $$
declare r text := app_private.current_role(); c jsonb; d jsonb; per jsonb; v_pid text := nullif(p_pid,''); ph text := right(regexp_replace(coalesce(p_phone,''),'\D','','g'),9); n int; acc uuid; accrole text; old text;
begin
 if r is null or r not in ('super_admin','manager','branch_admin','admin') then raise exception 'Ruxsat yo‘q.' using errcode='42501'; end if;
 if coalesce(p_pin,'') !~ '^\d{4}$' then raise exception 'Parol aynan 4 ta raqam bo‘lsin.' using errcode='22023'; end if;
 select data into d from app_private.app_state_store where key='newActionDirectorSharedV1' for update;
 if v_pid is null and length(ph)=9 then -- eski ochiq oynalar faqat telefon yuboradi
  select count(*), min(x->>'id') into n, v_pid from jsonb_array_elements(coalesce(d->'people','[]')) x where right(regexp_replace(coalesce(x->>'phone',''),'\D','','g'),9)=ph;
  if n<>1 then v_pid := null; end if;
 end if;
 if v_pid is null then raise exception 'O‘quvchi aniqlanmadi. Sahifani yangilab, qayta kiriting.' using errcode='22023'; end if;
 select x into per from jsonb_array_elements(coalesce(d->'people','[]')) x where x->>'id'=v_pid limit 1;
 c := app_private.st_ctx();
 if c->>'mode'='branch' then
  if per is not null and not ((app_private.st_ds_scope(d,c->>'b',c->'reals')->'vp') ? v_pid) then raise exception 'Bu o‘quvchi boshqa filialda.' using errcode='42501'; end if;
 elsif c->>'mode' is distinct from 'full' then raise exception 'Ruxsat yo‘q.' using errcode='42501'; end if;
 if length(ph)<>9 then ph := right(regexp_replace(coalesce(per->>'phone',''),'\D','','g'),9); end if;
 insert into app_private.student_pins(pid,pin,updated_at,updated_by) values(v_pid,p_pin,now(),auth.uid())
  on conflict (pid) do update set pin=excluded.pin, updated_at=now(), updated_by=excluded.updated_by;
 old := per->>'pin';
 if per is not null and old is distinct from p_pin then -- people[].pin ni st_pin_guard triggeri qo'yadi
  update app_private.app_state_store set version=version+1, updated_at=now(), updated_by=auth.uid() where key='newActionDirectorSharedV1';
 end if;
 select id, role::text into acc, accrole from public.profiles where phone='+998'||ph limit 1;
 if acc is not null and accrole='student' then perform public.set_short_password(acc,p_pin); else acc := null; end if;
 return jsonb_build_object('saved',true,'updated',acc is not null);
end $$;
revoke all on function public.student_pin_set(text,text,text) from public, anon;
grant execute on function public.student_pin_set(text,text,text) to authenticated;

insert into app_private.student_pins(pid,pin) select distinct on (x->>'id') x->>'id', x->>'pin'
 from app_private.app_state_store s, jsonb_array_elements(s.data->'people') x
 where s.key='newActionDirectorSharedV1' and coalesce(x->>'id','')<>'' and coalesce(x->>'pin','')<>'' order by x->>'id' on conflict (pid) do nothing;
drop trigger if exists st_pin_guard on app_private.app_state_store;
create trigger st_pin_guard before insert or update on app_private.app_state_store for each row when (new.key='newActionDirectorSharedV1') execute function app_private.st_pin_guard();
