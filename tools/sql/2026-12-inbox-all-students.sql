-- Xabarlar: paneliga hali kirmagan (hisobi yo'q) o'quvchilar ham ro'yxatda (Dilmurod, 2026-12-22: «barcha chiqaversin»). 2026-12-inbox.sql dan keyin.
-- Hisobi yo'q o'quvchiga yozilgan suhbat b = md5(person id) vaqtinchalik id va b_pid = CRM person id bilan saqlanadi;
-- o'quvchi birinchi marta kirganda inbox_unread() uni telefoni bo'yicha o'ziga biriktiradi (b = uning hisobi, b_pid = null).
alter table app_private.inbox_threads add column if not exists b_pid text;
create index if not exists inbox_threads_pid on app_private.inbox_threads(b_pid) where b_pid is not null;
drop function if exists app_private.inbox_people(), app_private.inbox_stu();

create or replace function app_private.inbox_stu()
 returns table(uid uuid, sname text, grp text, branch text, tphone text, pid text, acc boolean)
 language sql stable security definer set search_path to ''
as $function$
 with ds as materialized (select s.data d from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),
 reg as materialized (select x->>'id' id, lower(btrim(coalesce(x->>'name',''))) nm, app_private.d9(x->>'phone') ph from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'list')='array' then s.data->'list' else '[]' end) x
   where s.key='newActionStaffRegistryV1' and coalesce(x->>'status','Faol')='Faol' and coalesce(x->>'role','') ~* 'o.qituvchi'),
 pe as materialized (select x->>'id' id, app_private.d9(x->>'phone') ph, x->>'name' nm from ds, jsonb_array_elements(case when jsonb_typeof(d->'people')='array' then d->'people' else '[]' end) x),
 en as materialized (select e->>'personId' pid, e->>'group' g from ds, jsonb_array_elements(case when jsonb_typeof(d->'enrollments')='array' then d->'enrollments' else '[]' end) e where coalesce(e->>'status','') not in ('Arxiv','Bitirdi','Ko‘chirildi')),
 gr as materialized (select g->>'name' g, lower(btrim(coalesce(g->>'branch',''))) b, coalesce(g->>'teacherId','') tid, lower(btrim(coalesce(g->>'teacher',''))) t from ds, jsonb_array_elements(case when jsonb_typeof(d->'groups')='array' then d->'groups' else '[]' end) g where coalesce(g->>'status','') not in ('Arxiv','Yakunlangan'))
 select coalesce(p.id, md5('na-inbox-stu:'||pe.id)::uuid), coalesce(nullif(btrim(pe.nm),''),p.full_name,'—'), gr.g, gr.b,
  (select r.ph from reg r where case when gr.tid<>'' then r.id=gr.tid else gr.t<>'' and r.nm=gr.t end limit 1), pe.id, p.id is not null
 from pe join en on en.pid=pe.id join gr on gr.g=en.g
  left join (select distinct on (app_private.d9(q.phone)) q.id, q.full_name, app_private.d9(q.phone) ph from public.profiles q where q.active and q.role::text='student' order by app_private.d9(q.phone), q.id) p on p.ph=pe.ph and length(pe.ph)=9 $function$;

create or replace function app_private.inbox_people()
 returns table(uid uuid, pname text, prole text, sub text, pid text, acc boolean)
 language plpgsql stable security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid()); r text; myph text; bn text;
begin
 select p.role::text, app_private.d9(p.phone), lower(btrim(b.name)) into r, myph, bn from public.profiles p left join public.branches b on b.id=p.branch_id where p.id=me and p.active;
 if r is null or r='marketing' then return; end if;
 if r='student' then
  return query with s as materialized (select * from app_private.inbox_stu() x where x.uid=me)
   select p.id, p.full_name, p.role::text, case when p.role::text='teacher' then (select string_agg(distinct s.grp,', ' order by s.grp) from s where s.tphone=app_private.d9(p.phone)) when p.role::text='super_admin' then '' else coalesce(b.name,'') end, null::text, true
   from public.profiles p left join public.branches b on b.id=p.branch_id
   where p.active and (p.role::text='super_admin'
    or (p.role::text in ('manager','admin','branch_admin','supporter') and exists(select 1 from s where s.branch=lower(btrim(b.name))))
    or (p.role::text='teacher' and exists(select 1 from s where s.tphone=app_private.d9(p.phone))));
  return;
 end if;
 return query
  select p.id, p.full_name, p.role::text, coalesce(b.name,''), null::text, true from public.profiles p left join public.branches b on b.id=p.branch_id
   where p.active and p.id<>me and p.role::text in ('super_admin','manager','admin','branch_admin','supporter','teacher')
    and (r='super_admin' or p.role::text='super_admin' or (bn is not null and lower(btrim(b.name))=bn))
  union all
  select x.uid, string_agg(distinct x.sname,', '), 'student', string_agg(distinct x.grp,', '), min(x.pid), bool_or(x.acc) from app_private.inbox_stu() x
   where r='super_admin' or (r='teacher' and x.tphone=myph and length(myph)=9) or (r in ('manager','admin','branch_admin','supporter') and x.branch=bn)
   group by x.uid;
end $function$;

create or replace function public.inbox_contacts() returns jsonb language sql stable security definer set search_path to ''
as $function$ select coalesce(jsonb_agg(jsonb_build_object('id',uid,'name',pname,'role',prole,'sub',sub,'acc',acc) order by pname),'[]'::jsonb) from app_private.inbox_people() $function$;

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
 insert into app_private.inbox_threads(kind,a,b,a_name,b_name,a_role,b_role,a_sub,b_sub,last_by,last_text,b_new,b_pid)
  values(p_kind,me,p_to,coalesce(mn,''),coalesce(c.pname,''),mr,c.prole,coalesce(ms,''),coalesce(c.sub,''),me,left(t,160),1,case when c.acc then null else c.pid end) returning id into tid;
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
 if th.b_pid is null and not exists(select 1 from public.profiles p where p.id=case when th.a=me then th.b else th.a end and p.active) then raise exception 'Bu foydalanuvchining hisobi yopilgan, javob yozib bo‘lmaydi.'; end if;
 insert into app_private.inbox_msgs(id,thread,by_uid,text) values(p_id,p_thread,me,t);
 update app_private.inbox_threads x set last_at=now(), last_by=me, last_text=left(t,160), a_new=case when x.a=me then 0 else x.a_new+1 end, b_new=case when x.b=me then 0 else x.b_new+1 end where x.id=p_thread;
 return p_thread;
end $function$;

create or replace function public.inbox_list(p_before timestamptz default null) returns jsonb language sql stable security definer set search_path to ''
as $function$
 select coalesce(jsonb_agg(jsonb_build_object('id',x.id,'kind',x.kind,'name',case when x.a=x.me then x.b_name else x.a_name end,'role',case when x.a=x.me then x.b_role else x.a_role end,
   'sub',case when x.a=x.me then x.b_sub else x.a_sub end,'out',x.a=x.me,'wait',x.b_pid is not null,'last',x.last_text,'at',x.last_at,'mine',x.last_by=x.me,'new',case when x.a=x.me then x.a_new else x.b_new end,
   'seen',case when x.a=x.me then x.b_new else x.a_new end=0) order by x.last_at desc),'[]'::jsonb)
 from (select t.*, (select auth.uid()) me from app_private.inbox_threads t
   where (select auth.uid()) in (t.a,t.b) and coalesce(app_private.current_role(),'marketing')<>'marketing' and (p_before is null or t.last_at<p_before) order by t.last_at desc limit 50) x $function$;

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
  'seen',onew=0,'wait',th.b_pid is not null,'msgs',(select coalesce(jsonb_agg(jsonb_build_object('id',m.id,'mine',m.by_uid=me,'at',m.at,'text',m.text) order by m.n),'[]'::jsonb) from (select * from app_private.inbox_msgs q where q.thread=p_thread order by q.n desc limit 300) m));
end $function$;

create or replace function public.inbox_unread() returns jsonb language plpgsql volatile security definer set search_path to ''
as $function$
declare me uuid := (select auth.uid());
begin
 if app_private.current_role()='student' and exists(select 1 from app_private.inbox_threads t where t.b_pid is not null) then
  update app_private.inbox_threads t set b=me, b_pid=null where t.b_pid is not null and t.b_pid in (
   select x->>'id' from app_private.app_state_store s, jsonb_array_elements(case when jsonb_typeof(s.data->'people')='array' then s.data->'people' else '[]' end) x, public.profiles p
    where s.key='newActionDirectorSharedV1' and p.id=me and length(app_private.d9(p.phone))=9 and app_private.d9(x->>'phone')=app_private.d9(p.phone));
 end if;
 return (with x as (select t.id, case when t.a=(select auth.uid()) then t.a_new else t.b_new end nw, case when t.a=(select auth.uid()) then t.b_name else t.a_name end nm, t.kind, t.last_at from app_private.inbox_threads t where (select auth.uid()) in (t.a,t.b))
 select jsonb_build_object('n',coalesce(sum(nw),0),'last',(select jsonb_build_object('id',y.id,'name',y.nm,'kind',y.kind,'at',y.last_at) from x y where y.nw>0 order by y.last_at desc limit 1)) from x where nw>0);
end $function$;

revoke all on function app_private.inbox_stu(), app_private.inbox_people() from public, anon, authenticated;
revoke all on function public.inbox_contacts(), public.inbox_send(uuid,uuid,text,text), public.inbox_reply(uuid,uuid,text), public.inbox_list(timestamptz), public.inbox_open(uuid), public.inbox_unread() from public, anon;
grant execute on function public.inbox_contacts(), public.inbox_send(uuid,uuid,text,text), public.inbox_reply(uuid,uuid,text), public.inbox_list(timestamptz), public.inbox_open(uuid), public.inbox_unread() to authenticated;
