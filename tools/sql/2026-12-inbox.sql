-- Xabarlar (taklif, shikoyat, xabar): o'quvchi <-> ustoz/supporter/admin/menejer/direktor va xodimlar o'zaro (Dilmurod, 2026-12-22).
-- Alohida jadval (app_state emas), faqat RPC orqali. Suhbatni faqat ikki tomoni o'qiydi. O'chirish/tahrirlash yo'q.
-- Kim kimga yoza oladi — app_private.inbox_people(). Qaytarish: 2026-12-inbox.rollback.sql. Test: python3 tests/db/inbox_test.py
create table if not exists app_private.inbox_threads(
 id uuid primary key default gen_random_uuid(), kind text not null check (kind in ('taklif','shikoyat','xabar')),
 a uuid not null, b uuid not null, a_name text not null default '', b_name text not null default '', a_role text not null default '', b_role text not null default '',
 a_sub text not null default '', b_sub text not null default '',
 created_at timestamptz not null default now(), last_at timestamptz not null default now(), last_by uuid not null, last_text text not null default '',
 a_new int not null default 0, b_new int not null default 0, check (a<>b));
create index if not exists inbox_threads_a on app_private.inbox_threads(a,last_at desc);
create index if not exists inbox_threads_b on app_private.inbox_threads(b,last_at desc);
create table if not exists app_private.inbox_msgs(
 id uuid primary key, n bigint generated always as identity, thread uuid not null references app_private.inbox_threads(id) on delete cascade,
 by_uid uuid not null, at timestamptz not null default now(), text text not null);
create index if not exists inbox_msgs_t on app_private.inbox_msgs(thread,n);
create index if not exists inbox_msgs_by on app_private.inbox_msgs(by_uid,at);
alter table app_private.inbox_threads enable row level security; alter table app_private.inbox_msgs enable row level security;
revoke all on app_private.inbox_threads, app_private.inbox_msgs from public, anon, authenticated;

-- Hisobi bor o'quvchilar va ularning faol guruhlari (telefon bo'yicha; aka-uka bitta telefonda bo'lsa ikkalasining guruhlari)
create or replace function app_private.inbox_stu()
 returns table(uid uuid, sname text, grp text, branch text, tphone text)
 language sql stable security definer set search_path to ''
as $function$
 with ds as materialized (select s.data d from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),
 reg as materialized (select x->>'id' id, lower(btrim(coalesce(x->>'name',''))) nm, app_private.d9(x->>'phone') ph from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'list')='array' then s.data->'list' else '[]' end) x
   where s.key='newActionStaffRegistryV1' and coalesce(x->>'status','Faol')='Faol' and coalesce(x->>'role','') ~* 'o.qituvchi'),
 pe as materialized (select x->>'id' id, app_private.d9(x->>'phone') ph, x->>'name' nm from ds, jsonb_array_elements(case when jsonb_typeof(d->'people')='array' then d->'people' else '[]' end) x),
 en as materialized (select e->>'personId' pid, e->>'group' g from ds, jsonb_array_elements(case when jsonb_typeof(d->'enrollments')='array' then d->'enrollments' else '[]' end) e where coalesce(e->>'status','') not in ('Arxiv','Bitirdi','Ko‘chirildi')),
 gr as materialized (select g->>'name' g, lower(btrim(coalesce(g->>'branch',''))) b, coalesce(g->>'teacherId','') tid, lower(btrim(coalesce(g->>'teacher',''))) t from ds, jsonb_array_elements(case when jsonb_typeof(d->'groups')='array' then d->'groups' else '[]' end) g where coalesce(g->>'status','') not in ('Arxiv','Yakunlangan'))
 select p.id, coalesce(nullif(btrim(pe.nm),''),p.full_name), gr.g, gr.b,
  (select r.ph from reg r where case when gr.tid<>'' then r.id=gr.tid else gr.t<>'' and r.nm=gr.t end limit 1)
 from public.profiles p join pe on pe.ph=app_private.d9(p.phone) and length(pe.ph)=9 join en on en.pid=pe.id join gr on gr.g=en.g
 where p.active and p.role::text='student' $function$;

-- Joriy foydalanuvchi yangi xabar yoza oladiganlar
create or replace function app_private.inbox_people()
 returns table(uid uuid, pname text, prole text, sub text)
 language plpgsql stable security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid()); r text; myph text; bn text;
begin
 select p.role::text, app_private.d9(p.phone), lower(btrim(b.name)) into r, myph, bn from public.profiles p left join public.branches b on b.id=p.branch_id where p.id=me and p.active;
 if r is null or r='marketing' then return; end if;
 if r='student' then
  return query with s as materialized (select * from app_private.inbox_stu() x where x.uid=me)
   select p.id, p.full_name, p.role::text, case when p.role::text='teacher' then (select string_agg(distinct s.grp,', ' order by s.grp) from s where s.tphone=app_private.d9(p.phone)) when p.role::text='super_admin' then '' else coalesce(b.name,'') end
   from public.profiles p left join public.branches b on b.id=p.branch_id
   where p.active and (p.role::text='super_admin'
    or (p.role::text in ('manager','admin','branch_admin','supporter') and exists(select 1 from s where s.branch=lower(btrim(b.name))))
    or (p.role::text='teacher' and exists(select 1 from s where s.tphone=app_private.d9(p.phone))));
  return;
 end if;
 return query
  select p.id, p.full_name, p.role::text, coalesce(b.name,'') from public.profiles p left join public.branches b on b.id=p.branch_id
   where p.active and p.id<>me and p.role::text in ('super_admin','manager','admin','branch_admin','supporter','teacher')
    and (r='super_admin' or p.role::text='super_admin' or (bn is not null and lower(btrim(b.name))=bn))
  union all
  select x.uid, string_agg(distinct x.sname,', '), 'student', string_agg(distinct x.grp,', ') from app_private.inbox_stu() x
   where r='super_admin' or (r='teacher' and x.tphone=myph and length(myph)=9) or (r in ('manager','admin','branch_admin','supporter') and x.branch=bn)
   group by x.uid;
end $function$;

create or replace function public.inbox_contacts() returns jsonb language sql stable security definer set search_path to ''
as $function$ select coalesce(jsonb_agg(jsonb_build_object('id',uid,'name',pname,'role',prole,'sub',sub) order by pname),'[]'::jsonb) from app_private.inbox_people() $function$;

create or replace function app_private.inbox_clean(p_text text) returns text language plpgsql immutable set search_path to ''
as $function$ declare t text := btrim(coalesce(p_text,''), E' \t\r\n'); begin
 if t='' then raise exception 'Xabar matnini yozing.'; end if; if length(t)>2000 then raise exception 'Xabar 2000 belgidan oshmasin.'; end if; return t; end $function$;
create or replace function app_private.inbox_limit(me uuid) returns void language plpgsql security definer set search_path to ''
as $function$ begin
 perform pg_advisory_xact_lock(hashtext('inbox'||me::text));
 if (select count(*) from app_private.inbox_msgs m where m.by_uid=me and m.at>now()-interval '1 hour')>=40 then raise exception 'Juda ko‘p xabar yuborildi. Birozdan keyin yozing.'; end if; end $function$;

-- Yangi suhbat. p_id — brauzer bergan xabar id'si: aloqa uzilib qayta yuborilsa ikkinchi nusxa yozilmaydi
create or replace function public.inbox_send(p_id uuid, p_to uuid, p_kind text, p_text text) returns uuid language plpgsql security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid()); t text; c record; mr text; mn text; ms text; tid uuid; old record;
begin
 if me is null or p_id is null then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if p_kind is null or p_kind not in ('taklif','shikoyat','xabar') then raise exception 'Xabar turini tanlang.'; end if;
 t := app_private.inbox_clean(p_text); perform app_private.inbox_limit(me);
 select m.thread, m.by_uid into old from app_private.inbox_msgs m where m.id=p_id;
 if found then if old.by_uid=me then return old.thread; end if; raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 select * into c from app_private.inbox_people() x where x.uid=p_to limit 1;
 if not found then raise exception 'Bu odamga yozib bo‘lmaydi.' using errcode='42501'; end if;
 select p.role::text, p.full_name, coalesce(b.name,'') into mr, mn, ms from public.profiles p left join public.branches b on b.id=p.branch_id where p.id=me;
 if mr='student' then select coalesce(string_agg(distinct x.sname,', '),mn), coalesce(string_agg(distinct x.grp,', '),'') into mn, ms from app_private.inbox_stu() x where x.uid=me; end if;
 insert into app_private.inbox_threads(kind,a,b,a_name,b_name,a_role,b_role,a_sub,b_sub,last_by,last_text,b_new)
  values(p_kind,me,p_to,coalesce(mn,''),coalesce(c.pname,''),mr,c.prole,coalesce(ms,''),coalesce(c.sub,''),me,left(t,160),1) returning id into tid;
 insert into app_private.inbox_msgs(id,thread,by_uid,text) values(p_id,tid,me,t);
 return tid;
end $function$;

create or replace function public.inbox_reply(p_id uuid, p_thread uuid, p_text text) returns uuid language plpgsql security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid()); t text; th app_private.inbox_threads; old record;
begin
 if me is null or p_id is null or coalesce(app_private.current_role(),'marketing')='marketing' then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 t := app_private.inbox_clean(p_text); perform app_private.inbox_limit(me);
 select * into th from app_private.inbox_threads x where x.id=p_thread and me in (x.a,x.b) for update;
 if not found then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 select m.thread, m.by_uid into old from app_private.inbox_msgs m where m.id=p_id;
 if found then if old.by_uid=me and old.thread=p_thread then return p_thread; end if; raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if not exists(select 1 from public.profiles p where p.id=case when th.a=me then th.b else th.a end and p.active) then raise exception 'Bu foydalanuvchining hisobi yopilgan, javob yozib bo‘lmaydi.'; end if;
 insert into app_private.inbox_msgs(id,thread,by_uid,text) values(p_id,p_thread,me,t);
 update app_private.inbox_threads x set last_at=now(), last_by=me, last_text=left(t,160), a_new=case when x.a=me then 0 else x.a_new+1 end, b_new=case when x.b=me then 0 else x.b_new+1 end where x.id=p_thread;
 return p_thread;
end $function$;

create or replace function public.inbox_list(p_before timestamptz default null) returns jsonb language sql stable security definer set search_path to ''
as $function$
 select coalesce(jsonb_agg(jsonb_build_object('id',x.id,'kind',x.kind,'name',case when x.a=x.me then x.b_name else x.a_name end,'role',case when x.a=x.me then x.b_role else x.a_role end,
   'sub',case when x.a=x.me then x.b_sub else x.a_sub end,'out',x.a=x.me,'last',x.last_text,'at',x.last_at,'mine',x.last_by=x.me,'new',case when x.a=x.me then x.a_new else x.b_new end,
   'seen',case when x.a=x.me then x.b_new else x.a_new end=0) order by x.last_at desc),'[]'::jsonb)
 from (select t.*, (select auth.uid()) me from app_private.inbox_threads t
   where (select auth.uid()) in (t.a,t.b) and coalesce(app_private.current_role(),'marketing')<>'marketing' and (p_before is null or t.last_at<p_before) order by t.last_at desc limit 50) x $function$;

-- Suhbatni ochish: xabarlar + o'qildi belgisi
create or replace function public.inbox_open(p_thread uuid) returns jsonb language plpgsql security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid()); th app_private.inbox_threads; onew int;
begin
 select * into th from app_private.inbox_threads x where x.id=p_thread and me in (x.a,x.b);
 if not found or coalesce(app_private.current_role(),'marketing')='marketing' then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (case when th.a=me then th.a_new else th.b_new end)>0 then
  update app_private.inbox_threads x set a_new=case when x.a=me then 0 else x.a_new end, b_new=case when x.b=me then 0 else x.b_new end where x.id=p_thread; end if;
 onew := case when th.a=me then th.b_new else th.a_new end;
 return jsonb_build_object('id',th.id,'kind',th.kind,'name',case when th.a=me then th.b_name else th.a_name end,'role',case when th.a=me then th.b_role else th.a_role end,'sub',case when th.a=me then th.b_sub else th.a_sub end,
  'seen',onew=0,'msgs',(select coalesce(jsonb_agg(jsonb_build_object('id',m.id,'mine',m.by_uid=me,'at',m.at,'text',m.text) order by m.n),'[]'::jsonb) from (select * from app_private.inbox_msgs q where q.thread=p_thread order by q.n desc limit 300) m));
end $function$;

-- Yengil tekshiruv (panel har daqiqada so'raydi): o'qilmaganlar soni va oxirgi kelgan xabar
create or replace function public.inbox_unread() returns jsonb language sql stable security definer set search_path to ''
as $function$
 with x as (select t.id, case when t.a=(select auth.uid()) then t.a_new else t.b_new end nw, case when t.a=(select auth.uid()) then t.b_name else t.a_name end nm, t.kind, t.last_at from app_private.inbox_threads t where (select auth.uid()) in (t.a,t.b))
 select jsonb_build_object('n',coalesce(sum(nw),0),'last',(select jsonb_build_object('id',y.id,'name',y.nm,'kind',y.kind,'at',y.last_at) from x y where y.nw>0 order by y.last_at desc limit 1)) from x where nw>0 $function$;

revoke all on function app_private.inbox_stu(), app_private.inbox_people(), app_private.inbox_clean(text), app_private.inbox_limit(uuid) from public, anon, authenticated;
revoke all on function public.inbox_contacts(), public.inbox_send(uuid,uuid,text,text), public.inbox_reply(uuid,uuid,text), public.inbox_list(timestamptz), public.inbox_open(uuid), public.inbox_unread() from public, anon;
grant execute on function public.inbox_contacts(), public.inbox_send(uuid,uuid,text,text), public.inbox_reply(uuid,uuid,text), public.inbox_list(timestamptz), public.inbox_open(uuid), public.inbox_unread() to authenticated;
