-- ============================================================================
-- Hodisalar tarixi alohida jadvalda (2026-12-22, Dilmurod tasdiqlagan audit taklifi).
-- Muammo: «Guruhlar va o'quvchilar» bo'limi (newActionDirectorSharedV1) bitta qatorda, 75% i — hodisalar tarixi (davomat, to'lov, tahrir…).
--  Har bir davomat belgisi 1,1 MB ni qayta yozar, har bir ochiq panel esa shuncha qayta yuklab olardi; kuniga +60–80 ming belgi.
-- Yechim: hodisalar app_private.ds_events jadvalida. Qatorda faqat guruh/o'quvchi/yozilishlar («o'zak») qoladi.
--  * public.app_state ko'rinishi, state_put, student_put, student_state, kechki zaxira — avvalgidek TO'LIQ qiymat bilan ishlaydi (eski sahifalar buzilmaydi).
--  * ds_pull(versiya, soni, nazorat yig'indisi) — faqat o'zgargan hodisalar (va o'zgargan bo'lsa o'zak);
--  * ds_put(versiya, o'zak|null, yangi/o'zgargan hodisalar, o'chirilganlar) — faqat farq yoziladi. Huquq qoidalari avvalgidek.
--  * Bitta versiya raqami: har yozuvchi avval shu qatorni qulflaydi, hodisaning rev/crev = shu yozuvdagi versiya.
-- To'g'ridan-to'g'ri SQL bilan ishlash: o'qish — app_private.ds_full(data); «events»li to'liq qiymat yozilsa trigger o'zi jadvalga ajratadi,
--  «events»siz yozilsa hodisalarga tegilmaydi; birdan 200 tadan ortiq (va 30% dan ko'p) hodisa yo'qolsa — rad etiladi
--  (ataylab bo'lsa: set local app.ds_bulk='on').
-- Qaytarish: 2026-12-ds-events.rollback.sql. Test: python3 tests/db/ds_events_test.py, python3 tests/sync/ds_events_ui_test.py
-- ============================================================================
begin;
set local lock_timeout='6s';
lock table app_private.app_state_store in share row exclusive mode;
create temp table _ds0 on commit drop as select data, version from app_private.app_state_store where key='newActionDirectorSharedV1';

create table app_private.ds_events(
 id text primary key, ord bigint generated always as identity, data jsonb not null,
 crev bigint not null, rev bigint not null, del boolean not null default false,
 grp text generated always as (data->>'group') stored, brn text generated always as (data->>'branch') stored,
 pid text generated always as (data->>'personId') stored, eid text generated always as (data->>'enrollmentId') stored, typ text generated always as (data->>'type') stored,
 atn bigint not null generated always as (case when data->>'at' ~ '^.{11}[0-9]{2}:[0-9]{2}:[0-9]{2}[.][0-9]{3}' then translate(substr(data->>'at',12,12),':.','')::bigint else 0 end) stored);
create index ds_events_rev on app_private.ds_events(rev);
alter table app_private.ds_events enable row level security;
revoke all on app_private.ds_events from public, anon, authenticated;
alter table app_private.app_state_store add column if not exists core_version bigint;

insert into app_private.ds_events(id,data,crev,rev)
 select id, x, v, v from (select distinct on (id) id, x, o, v from (select coalesce(nullif(x->>'id',''),'x'||md5(x::text)) id, x, o, s.version v from _ds0 s, jsonb_array_elements(case when jsonb_typeof(s.data->'events')='array' then s.data->'events' else '[]' end) with ordinality t(x,o) where jsonb_typeof(x)='object') q order by id, o desc) z order by o;

update app_private.app_state_store set data = data - 'events', core_version = version where key='newActionDirectorSharedV1' and jsonb_typeof(data)='object';

-- to'liq qiymat (o'zak + hodisalar)
create or replace function app_private.ds_full(d jsonb) returns jsonb
language sql stable security definer set search_path to '' as $$
 select case when jsonb_typeof(d)='object' then d || jsonb_build_object('events',(select coalesce(jsonb_agg(e.data order by e.ord),'[]'::jsonb) from app_private.ds_events e where not e.del)) else d end $$;

-- qatorga «events» bilan yozilsa — farqi jadvalga, qatorda o'zak qoladi
create or replace function app_private.st_ds_split() returns trigger
language plpgsql security definer set search_path to '' as $$
declare ev jsonb; n int; k int; c int;
begin
 if new.key <> 'newActionDirectorSharedV1' then return new; end if;
 if jsonb_typeof(new.data) is distinct from 'object' then
  -- masalan eski SQL: jsonb_set(data,'{events}',data->'events'||…) — endi qatorda events yo'q, natija NULL bo'lib hammasini o'chirardi
  if tg_op='UPDATE' and jsonb_typeof(old.data)='object' then raise exception 'Guruh/o‘quvchilar bo‘limini bo‘shatib bo‘lmaydi. Hodisalar app_private.ds_events jadvalida: to‘liq qiymat — app_private.ds_full(data)' using errcode='22023'; end if;
  return new;
 end if;
 ev := new.data->'events'; new.data := new.data - 'events';
 if jsonb_typeof(ev)='array' then
  with z as materialized (select distinct on (id) id, x, o from (select coalesce(nullif(x->>'id',''),'x'||md5(x::text)) id, x, o from jsonb_array_elements(ev) with ordinality t(x,o) where jsonb_typeof(x)='object') q order by id, o desc)
  select count(*) filter (where not e.del), count(*) filter (where not e.del and z.id is null), count(*) filter (where e.id is null or e.del and z.id is not null or not e.del and (z.id is null or e.data<>z.x))
   into n, k, c from app_private.ds_events e full join z on z.id=e.id;
  if tg_op='UPDATE' and k > 200 and k*10 > n*3 and coalesce(current_setting('app.ds_bulk',true),'')<>'on' then
   raise exception 'Hodisalar tarixi: birdan % ta yozuv o‘chirilishi rad etildi (jami %)', k, n using errcode='22023'; end if;
 else c := 0; end if;
 -- versiyasiz SQL tuzatish ham panellarga yetib borsin
 if tg_op='UPDATE' and new.version <= old.version and (c>0 or new.data is distinct from old.data) then new.version := old.version+1; end if;
 if c > 0 then
  with z as materialized (select distinct on (id) id, x, o from (select coalesce(nullif(x->>'id',''),'x'||md5(x::text)) id, x, o from jsonb_array_elements(ev) with ordinality t(x,o) where jsonb_typeof(x)='object') q order by id, o desc),
   u as (update app_private.ds_events e set data=z.x, rev=new.version from z where z.id=e.id and not e.del and e.data<>z.x),
   b as (update app_private.ds_events e set data=z.x, rev=new.version, crev=new.version, del=false, ord=default from z where z.id=e.id and e.del),
   r as (update app_private.ds_events e set del=true, rev=new.version where not e.del and not exists(select 1 from z where z.id=e.id))
  insert into app_private.ds_events(id,data,crev,rev) select z.id, z.x, new.version, new.version from z where not exists(select 1 from app_private.ds_events e where e.id=z.id) order by z.o;
 end if;
 if tg_op='INSERT' then new.core_version := new.version;
 elsif new.data is distinct from old.data or old.core_version is null then new.core_version := new.version; end if;
 return new;
end $$;
drop trigger if exists st_zz_ds_split on app_private.app_state_store;
create trigger st_zz_ds_split before insert or update on app_private.app_state_store for each row when (new.key='newActionDirectorSharedV1') execute function app_private.st_ds_split();

-- Xodimga ko'rinadigan hodisalar (o'chirilganlari ham — «yo'qoldi» deb xabar berish uchun). Qoida: st_ds_view / st_rs_ds_view bilan bir xil
create or replace function app_private.ds_ev(c jsonb, core jsonb) returns setof app_private.ds_events
language plpgsql stable security definer set search_path to '' as $$
declare m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vg jsonb; hg jsonb; ve jsonb; vp jsonb; g text[];
begin
 if m in ('full','staff') then return query select * from app_private.ds_events; return; end if;
 if m='branch' then
  sc := app_private.st_ds_scope(core,b,reals);
  vg := app_private.st_idset(sc->'vg'); hg := app_private.st_idset(sc->'hg'); ve := app_private.st_idset(sc->'ve'); vp := app_private.st_idset(sc->'vp');
  return query select e.* from app_private.ds_events e where case when coalesce(e.brn,'')<>'' and reals ? lower(btrim(e.brn)) then lower(btrim(e.brn))=b
    when coalesce(e.grp,'')<>'' and hg ? e.grp then false when coalesce(e.grp,'')<>'' and vg ? e.grp then true
    when coalesce(e.eid,'')<>'' then ve ? e.eid when coalesce(e.pid,'')<>'' then vp ? e.pid else true end;
  return;
 end if;
 if m in ('teacher','sup') then
  g := array(select jsonb_array_elements_text(app_private.st_rs_scope(core,c)->'g'));
  return query select e.* from app_private.ds_events e where e.grp = any(g) and (m='teacher' or coalesce(e.typ,'') in ('attendance','group-module'));
 end if;
end $$;

-- O'qish: p_known — brauzerdagi versiya, p_n/p_c — undagi hodisalar soni va vaqtlar yig'indisi (ko'rish doirasi o'zgargan bo'lsa mos kelmaydi -> to'liq beriladi)
create or replace function public.ds_pull(p_known bigint default 0, p_n bigint default 0, p_c numeric default 0) returns jsonb
language plpgsql stable security definer set search_path to '' as $$
declare k constant text := 'newActionDirectorSharedV1'; c jsonb; core jsonb; v bigint; cv bigint; kn bigint := coalesce(p_known,0); fl boolean; evs jsonb; gone jsonb; n bigint; s numeric;
begin
 if not app_private.st_can_read(k) then return null; end if;
 select data, version, coalesce(core_version,version) into core, v, cv from app_private.app_state_store where key=k;
 if not found then return null; end if;
 c := app_private.st_ctx();
 if c->>'mode' in ('none','mk') then return null; end if;
 fl := kn<=0 or kn>v;
 with vis as materialized (select e.id, e.ord, e.crev, e.rev, e.del, e.atn, case when not e.del then e.data end data from app_private.ds_ev(c,core) e),
  t as (select count(*) filter (where crev<=kn and (not del or rev>kn)) n, coalesce(sum(atn) filter (where crev<=kn and (not del or rev>kn)),0) s from vis),
  f as (select fl or t.n is distinct from p_n or t.s is distinct from p_c x from t)
 select f.x, (select coalesce(jsonb_agg(data order by ord),'[]'::jsonb) from vis where not del and (f.x or rev>kn)),
        case when f.x then '[]'::jsonb else (select coalesce(jsonb_agg(id),'[]'::jsonb) from vis where del and rev>kn and crev<=kn) end into fl, evs, gone from f;
 return jsonb_build_object('version',v,'full',fl,'core',case when fl or cv>kn then app_private.state_view(k,core)-'events' end,'events',evs,'gone',gone);
end $$;

-- Yozish: qoida state_put -> st_ds_merge_branch / st_ds_merge_teacher bilan bir xil.
-- Javob: version; fix=true — server biror hodisani qabul qilmadi (brauzer to'liq qayta oladi); core — server o'zakni boshqacha saqlagan bo'lsa (masalan parol himoyasi), haqiqiy nusxasi
create or replace function public.ds_put(p_version bigint, p_core jsonb default null, p_up jsonb default '[]', p_del jsonb default '[]') returns jsonb
language plpgsql security definer set search_path to '' as $$
declare k constant text := 'newActionDirectorSharedV1'; c jsonb; m text; b text; reals jsonb; cur bigint; core jsonb; nc jsonb; nv bigint; sc jsonb; hg jsonb; g text[]; bad int := 0; ch int := 0; x int; seen jsonb;
begin
 if not app_private.state_can(k,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 p_up := case when jsonb_typeof(p_up)='array' then p_up else '[]' end; p_del := case when jsonb_typeof(p_del)='array' then p_del else '[]' end;
 if p_core is not null and jsonb_typeof(p_core)='null' then p_core := null; end if;
 if p_core is not null and jsonb_typeof(p_core)<>'object' then raise exception 'Ma’lumot noto‘g‘ri' using errcode='22023'; end if;
 if coalesce(octet_length(p_core::text),0)+octet_length(p_up::text) > 8000000 then raise exception 'Ma’lumot juda katta'; end if;
 if exists(select 1 from jsonb_array_elements(p_up) e where coalesce(e->>'id','')='') then raise exception 'Hodisa id si yo‘q' using errcode='22023'; end if;
 c := app_private.st_ctx(); m := c->>'mode'; b := c->>'b'; reals := c->'reals';
 if m not in ('full','staff','branch','teacher') then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 select version, data into cur, core from app_private.app_state_store where key=k for update;
 if not found or cur is distinct from p_version then raise exception 'conflict' using errcode='40001'; end if;
 nv := cur+1;
 nc := case when p_core is null then core else app_private.state_merge(k,core,p_core-'events')-'events' end;
 if jsonb_array_length(p_up)>0 or jsonb_array_length(p_del)>0 then
  if m='branch' then sc := app_private.st_ds_scope(core,b,reals); hg := app_private.st_idset(sc->'hg');
  elsif m='teacher' then g := array(select jsonb_array_elements_text(app_private.st_rs_scope(core,c)->'g')); end if;
  if jsonb_array_length(p_del) > 200 then
   select count(*) into x from app_private.ds_events e where not e.del;
   if jsonb_array_length(p_del)*10 > x*3 then raise exception 'Hodisalar tarixi: birdan % ta yozuv o‘chirilishi rad etildi (jami %)', jsonb_array_length(p_del), x using errcode='22023'; end if;
  end if;
  with vis as materialized (select e.id from app_private.ds_ev(c,core) e where not e.del),
   up as materialized (select distinct on (e->>'id') e->>'id' id, e, o from jsonb_array_elements(p_up) with ordinality t(e,o) order by e->>'id', o desc),
   j as materialized (select up.id, up.e, up.o, d.id is not null and not d.del ex, d.id is not null ph, d.data<>up.e df, exists(select 1 from vis where vis.id=up.id) v,
      case when m='teacher' then coalesce(up.e->>'group' = any(g),false)
           when m='branch' then not ((coalesce(up.e->>'branch','')<>'' and (reals ? lower(btrim(up.e->>'branch'))) and lower(btrim(up.e->>'branch'))<>b) or (coalesce(up.e->>'group','')<>'' and hg ? (up.e->>'group')))
           else true end okn from up left join app_private.ds_events d on d.id=up.id),
   u as (update app_private.ds_events d set data=j.e, rev=nv from j where d.id=j.id and j.ex and j.df and j.v and j.okn returning 1),
   ub as (update app_private.ds_events d set data=j.e, rev=nv, crev=nv, del=false, ord=default from j where d.id=j.id and j.ph and not j.ex and (m<>'teacher' or j.okn) returning 1),
   i as (insert into app_private.ds_events(id,data,crev,rev) select j.id, j.e, nv, nv from j where not j.ph and (m<>'teacher' or j.okn) order by j.o returning 1),
   dl as materialized (select distinct z id from jsonb_array_elements_text(p_del) z where not exists(select 1 from up where up.id=z)),
   r as (update app_private.ds_events d set del=true, rev=nv from dl where d.id=dl.id and not d.del and exists(select 1 from vis where vis.id=dl.id) returning 1)
  select (select count(*) from u)+(select count(*) from ub)+(select count(*) from i)+(select count(*) from r),
         (select count(*) from j where (ex and df and not (v and okn)) or (not ex and m='teacher' and not okn))
         + (select count(*) from dl join app_private.ds_events d on d.id=dl.id where not d.del and not exists(select 1 from vis where vis.id=dl.id)) into ch, bad;
 end if;
 if nc = core and ch=0 then nv := cur;
 else update app_private.app_state_store set data=nc, version=nv, updated_at=now(), updated_by=auth.uid() where key=k returning data into core; end if;
 if p_core is not null then seen := app_private.state_view(k,core)-'events'; if seen = p_core-'events' then seen := null; end if; end if;
 return jsonb_build_object('version',nv,'fix',bad>0,'core',seen);
end $$;

-- Eski yo'llar: to'liq qiymat bilan, avvalgidek
create or replace view public.app_state with (security_barrier=true) as
 select s.key, app_private.state_view(s.key, case when s.key='newActionDirectorSharedV1' then app_private.ds_full(s.data) else s.data end) as data, s.version, s.updated_at, s.updated_by
 from app_private.app_state_store s where app_private.st_can_read(s.key);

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
 if p_key = 'newActionDirectorSharedV1' then curdata := app_private.ds_full(curdata); end if;
 if p_key = 'newActionContentV1' then nd := app_private.st_content_merge(curdata, p_data);
 else nd := app_private.state_merge(p_key,curdata,p_data); end if;
 if nd = curdata then return cur; end if;
 -- avtomatik nusxalar: faqat hisoblangan vaqt («at») farq qilsa — o'zgarish yo'q
 if p_key in ('newActionStudentLedgerV1','newActionStaffRatingPubV1') and jsonb_typeof(nd)='object' and jsonb_typeof(curdata)='object' and nd - 'at' = curdata - 'at' then return cur; end if;
 update app_private.app_state_store set data=nd, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;

CREATE OR REPLACE FUNCTION public.student_put(p_key text, p_data jsonb)
 RETURNS bigint
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare pid text := app_private.student_pid(); cur jsonb; nv jsonb; myg jsonb; me_name text; dk jsonb; ver bigint;
begin
 if pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 if octet_length(p_data::text) > 6000000 then raise exception 'Ma’lumot juda katta'; end if;
 insert into app_private.app_state_store(key,data,version) values(p_key,'{}'::jsonb,0) on conflict(key) do nothing;
 select data into cur from app_private.app_state_store where key=p_key for update;
 if p_key='newActionDirectorSharedV1' then cur := app_private.ds_full(cur); end if;
 cur := coalesce(cur,'{}'::jsonb);
 if p_key in ('newActionStudentAppV1','newActionWordTestV1') then
  if p_data->'u'->pid is null then return null; end if;
  nv := jsonb_set(case when jsonb_typeof(cur->'u')='object' then cur else cur||'{"u":{}}'::jsonb end, array['u',pid], p_data->'u'->pid, true);
 elsif p_key='newActionSpeakAudioV1' then
  nv := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(cur) as t(k,v) where k not like pid||'|%')
     || (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(p_data,'{}'::jsonb)) as t(k,v) where k like pid||'|%');
 elsif p_key='newActionStudentWorksV1' then
  nv := cur || jsonb_build_object('items',
    (select coalesce(jsonb_agg(case when w->>'studentId'=pid and n.x is not null then w || jsonb_strip_nulls(jsonb_build_object('dispute',n.x->'dispute','status',case when n.x ? 'dispute' and not (w ? 'dispute') then n.x->'status' end)) else w end),'[]'::jsonb)
      from jsonb_array_elements(coalesce(cur->'items','[]'::jsonb)) w left join lateral (select y as x from jsonb_array_elements(coalesce(p_data->'items','[]'::jsonb)) y where y->>'id'=w->>'id' limit 1) n on true)
    || (select coalesce(jsonb_agg(y),'[]'::jsonb) from jsonb_array_elements(coalesce(p_data->'items','[]'::jsonb)) y where y->>'studentId'=pid and not exists(select 1 from jsonb_array_elements(coalesce(cur->'items','[]'::jsonb)) w where w->>'id'=y->>'id')));
 elsif p_key='newActionDirectorSharedV1' then
  dk := cur;
  select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=pid;
  select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=pid;
  -- o'z rasmi
  nv := jsonb_set(dk,'{people}',(select coalesce(jsonb_agg(case when x->>'id'=pid then (x - 'photo') || jsonb_strip_nulls(jsonb_build_object('photo',(select y->'photo' from jsonb_array_elements(coalesce(p_data->'people','[]'::jsonb)) y where y->>'id'=pid limit 1))) else x end),'[]'::jsonb) from jsonb_array_elements(coalesce(dk->'people','[]'::jsonb)) x));
  -- o'z yozilishlaridagi to'lov va'dasi
  nv := jsonb_set(nv,'{enrollments}',(select coalesce(jsonb_agg(case when e->>'personId'=pid and n.y is not null then (e - 'payPromise' - 'payPromiseBy') || jsonb_strip_nulls(jsonb_build_object('payPromise',n.y->'payPromise','payPromiseBy',n.y->'payPromiseBy')) else e end),'[]'::jsonb)
     from jsonb_array_elements(coalesce(nv->'enrollments','[]'::jsonb)) e left join lateral (select y from jsonb_array_elements(coalesce(p_data->'enrollments','[]'::jsonb)) y where y->>'id'=e->>'id' limit 1) n on true));
  -- hodisalar: o'z guruh xabarlarini o'chirish va yangilarini qo'shish
  nv := jsonb_set(nv,'{events}',
     (select coalesce(jsonb_agg(v),'[]'::jsonb) from jsonb_array_elements(coalesce(nv->'events','[]'::jsonb)) v
       where not (v->>'type'='groupmsg' and v->>'actor'=me_name and myg ? (v->>'group') and not exists(select 1 from jsonb_array_elements(coalesce(p_data->'events','[]'::jsonb)) y where y->>'id'=v->>'id')))
   || (select coalesce(jsonb_agg(y),'[]'::jsonb) from jsonb_array_elements(coalesce(p_data->'events','[]'::jsonb)) y
       where y->>'actor'=me_name and (y->>'personId' is null or y->>'personId'='' or y->>'personId'=pid) and (myg ? (y->>'group'))
         and not exists(select 1 from jsonb_array_elements(coalesce(dk->'events','[]'::jsonb)) v where v->>'id'=y->>'id')));
 else
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 if nv is distinct from cur then
  update app_private.app_state_store set data=nv, version=version+1, updated_at=now(), updated_by=(select auth.uid()) where key=p_key returning version into ver;
 else select version into ver from app_private.app_state_store where key=p_key; end if;
 return ver;
end $function$;

create or replace function app_private.student_state_k(p_known jsonb) returns jsonb
language plpgsql stable security definer set search_path to '' as $function$
declare v_pid text := app_private.student_pid(); dk jsonb; myg jsonb; mates jsonb; out jsonb := '{}'::jsonb; r record; x0 jsonb; d jsonb; me_name text;
begin
 if v_pid is null then raise exception 'O‘quvchi topilmadi' using errcode='42501'; end if;
 for r in select key, version from app_private.app_state_store
   where key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionWordTestV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionSpeakAudioV1','newActionContentV1','newActionHolidaysV1')
      or key like 'newActionDemo%' loop
  if coalesce((p_known->>r.key)::bigint,-1) = r.version then out := out || jsonb_build_object(r.key,jsonb_build_object('version',r.version,'same',true)); continue; end if;
  if dk is null and r.key in ('newActionDirectorSharedV1','newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1') then
   select data into dk from app_private.app_state_store where key='newActionDirectorSharedV1';
   select coalesce(jsonb_agg(distinct e->>'group'),'[]'::jsonb) into myg from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where e->>'personId'=v_pid;
   select coalesce(jsonb_agg(distinct e->>'personId'),'[]'::jsonb) into mates from jsonb_array_elements(coalesce(dk->'enrollments','[]'::jsonb)) e where myg ? (e->>'group');
   select x->>'name' into me_name from jsonb_array_elements(dk->'people') x where x->>'id'=v_pid;
  end if;
  if r.key='newActionDirectorSharedV1' then x0 := dk; else select data into x0 from app_private.app_state_store where key=r.key; end if;
  d := null;
  if r.key='newActionDirectorSharedV1' then
   d := (x0 - 'people' - 'enrollments' - 'events' - 'marketingShares')
    || jsonb_build_object(
     'people',(select coalesce(jsonb_agg(case when x->>'id'=v_pid then x else jsonb_build_object('id',x->'id','name',x->'name','photo',x->'photo') end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'people','[]'::jsonb)) x where mates ? (x->>'id') or x->>'id'=v_pid),
     'enrollments',(select coalesce(jsonb_agg(case when e->>'personId'=v_pid then e else e - 'balance' - 'payPromise' - 'payPromiseBy' - 'discount' end),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'enrollments','[]'::jsonb)) e where myg ? (e->>'group') or e->>'personId'=v_pid),
     'events',(select coalesce(jsonb_agg(e.data order by e.ord),'[]'::jsonb) from app_private.ds_events e where not e.del and (e.pid is null or e.pid='' or e.pid=v_pid) and (myg ? e.grp or e.pid=v_pid)));
  elsif r.key='newActionStudentAppV1' then
   d := (x0 - 'u') || jsonb_build_object('u',(select coalesce(jsonb_object_agg(k, case when k=v_pid then v else jsonb_build_object('attempts',(select coalesce(jsonb_agg(jsonb_build_object('group',a->'group','mod',a->'mod','sec',a->'sec','score',a->'score','first',a->'first')),'[]'::jsonb) from jsonb_array_elements(coalesce(v->'attempts','[]'::jsonb)) a)) end),'{}'::jsonb) from jsonb_each(coalesce(x0->'u','{}'::jsonb)) as t(k,v) where k=v_pid or mates ? k));
  elsif r.key='newActionKidsV1' then
   d := (x0 - 'grades' - 'daily') || jsonb_build_object(
     'grades',(select coalesce(jsonb_agg(g),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'grades','[]'::jsonb)) g where myg ? (g->>'group')),
     'daily',(select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(coalesce(x0->'daily','{}'::jsonb)) as t(k,v) where k=v_pid or mates ? k));
  elsif r.key='newActionStudentLedgerV1' then
   d := jsonb_build_object('at',x0->'at','by',jsonb_strip_nulls(jsonb_build_object(v_pid,x0->'by'->v_pid)));
  elsif r.key='newActionLedgerEditsV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like '%|'||v_pid||'|%');
  elsif r.key in ('newActionWordTestV1') then
   d := (x0 - 'u') || jsonb_build_object('u',jsonb_strip_nulls(jsonb_build_object(v_pid,x0->'u'->v_pid)));
  elsif r.key='newActionStudentWorksV1' then
   d := (x0 - 'items') || jsonb_build_object('items',(select coalesce(jsonb_agg(w),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'items','[]'::jsonb)) w where w->>'studentId'=v_pid));
  elsif r.key='newActionStudentOutcomesV1' then
   d := jsonb_build_object('finalExams',(select coalesce(jsonb_agg(f),'[]'::jsonb) from jsonb_array_elements(coalesce(x0->'finalExams','[]'::jsonb)) f where f->>'studentId'=v_pid or f->>'student'=me_name));
  elsif r.key='newActionSpeakAudioV1' then
   d := (select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) from jsonb_each(x0) as t(k,v) where k like v_pid||'|%');
  else d := x0;
  end if;
  if d is not null then out := out || jsonb_build_object(r.key, jsonb_build_object('data',d,'version',r.version)); end if;
 end loop;
 return jsonb_build_object('pid',v_pid,'keys',out);
end $function$;

create or replace function app_private.take_daily_backup() returns void
language plpgsql security definer set search_path to '' as $function$
declare
 t text;
 tbls text[] := array['profiles','students','enrollments','payments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays'];
begin
 insert into app_private.daily_backups(kind,key,data,version)
  select 'app_state', key, case when key='newActionDirectorSharedV1' then app_private.ds_full(data) else data end, version from app_private.app_state_store;
 foreach t in array tbls loop
  execute format('insert into app_private.daily_backups(kind,key,data) select %L, null, coalesce(jsonb_agg(to_jsonb(x)),''[]''::jsonb) from public.%I x', t, t);
 end loop;
 -- kechki zaxiralar (app_state va jadval nusxalari): 30 kun
 delete from app_private.daily_backups where taken_at < now() - interval '30 days';
 -- qo'lda olingan nusxalar (kind app_state ham, jadval nomi ham emas): 3 kun.
 -- Bepul tarif diskini bir kechada ortiqcha yuklamaslik uchun bir martada ko'pi bilan 20 ta (eng eskisidan).
 delete from app_private.daily_backups where id in (
  select id from app_private.daily_backups
   where kind <> 'app_state' and kind <> all(tbls)
     and taken_at < now() - interval '3 days'
   order by id
   limit 20);
end $function$;

revoke all on function app_private.ds_full(jsonb), app_private.st_ds_split(), app_private.ds_ev(jsonb,jsonb) from public, anon, authenticated;
grant execute on function app_private.ds_full(jsonb) to authenticated, service_role;
revoke all on function public.ds_pull(bigint,bigint,numeric), public.ds_put(bigint,jsonb,jsonb,jsonb) from public, anon;
grant execute on function public.ds_pull(bigint,bigint,numeric), public.ds_put(bigint,jsonb,jsonb,jsonb) to authenticated, service_role;

-- Tekshiruv: ko'chirilgan ma'lumot avvalgisi bilan, har faol xodim ko'radigan qismi eski yo'l bilan aynan bir xil bo'lmasa, hammasi bekor qilinadi
do $chk$ declare p record; o jsonb; n jsonb; core jsonb; ful jsonb; begin
 if exists(select 1 from _ds0 z join app_private.app_state_store s on s.key='newActionDirectorSharedV1' where app_private.ds_full(s.data) is distinct from (case when jsonb_typeof(z.data)='object' and not z.data ? 'events' then z.data||'{"events":[]}' else z.data end) or s.version<>z.version or s.data ? 'events') then
  raise exception 'ko‘chirilgan ma’lumot mos emas'; end if;
 select data into core from app_private.app_state_store where key='newActionDirectorSharedV1'; ful := app_private.ds_full(core);
 for p in select id, role from public.profiles where role<>'student' and coalesce(active,true) loop
  perform set_config('request.jwt.claim.sub',p.id::text,true), set_config('request.jwt.claims',json_build_object('sub',p.id,'role','authenticated')::text,true);
  if app_private.st_can_read('newActionDirectorSharedV1') and app_private.st_ctx()->>'mode' not in ('none','mk') then
   o := app_private.state_view('newActionDirectorSharedV1',ful); n := public.ds_pull(0);
   if n->'core' is distinct from o-'events' or n->'events' is distinct from coalesce(o->'events','[]') then raise exception 'xodim ko‘rinishi mos emas: % (%)', p.role, p.id; end if;
  end if;
 end loop;
 perform set_config('request.jwt.claim.sub','',true), set_config('request.jwt.claims','',true);
end $chk$;
commit;
