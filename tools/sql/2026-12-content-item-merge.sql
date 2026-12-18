-- ============================================================================
-- newActionContentV1 (darslar banki): elementlar yo'qolishidan himoya
--  * state_put butun items'ni almashtirmaydi: element (dars) darajasida birlashtiradi.
--  * Mijozda yo'q element o'chirilmaydi; o'chirish faqat deleted{kalit:vaqt} orqali.
--  * Har bir o'zgargan element _t (ms) bilan belgilanadi; eski (_t kichik) nusxa yangisini bosmaydi.
--  * Har yozishdan oldin (element kamaysa yoki soatda 1 marta) state_backups'ga zaxira, oxirgi 30 tasi saqlanadi.
--  * Kontentni RPC orqali butunlay o'chirib bo'lmaydi.
-- ============================================================================

create or replace function app_private.st_content_merge(db jsonb, cl jsonb) returns jsonb
language plpgsql immutable set search_path to '' as $$
declare di jsonb; ci jsonb; del jsonb; it jsonb;
begin
 if db is null then return cl; end if;
 di := case when jsonb_typeof(db->'items')='object' then db->'items' else '{}' end;
 ci := case when jsonb_typeof(cl->'items')='object' then cl->'items' else '{}' end;
 select coalesce(jsonb_object_agg(k, m),'{}') into del from (
   select k, max(case when jsonb_typeof(v)='number' then (v#>>'{}')::numeric else 0 end) m from (
     select * from jsonb_each(case when jsonb_typeof(db->'deleted')='object' then db->'deleted' else '{}' end)
     union all select * from jsonb_each(case when jsonb_typeof(cl->'deleted')='object' then cl->'deleted' else '{}' end)) u(k,v)
   group by k) t;
 select coalesce(jsonb_object_agg(k, v),'{}') into it from (
   select k, case when c is null then d when d is null then c when c = d then d
     when coalesce((c->>'_t')::numeric,0) < coalesce((d->>'_t')::numeric,0) then d else c end v
   from (select coalesce(a.k,b.k) k, a.v d, b.v c from jsonb_each(di) a(k,v) full join jsonb_each(ci) b(k,v) on a.k=b.k) x) y
  where not (del ? k and (del->>k)::numeric >= coalesce((v->>'_t')::numeric,0));
 return db || cl || jsonb_build_object('items',it,'deleted',del,
   'seeded',(case when jsonb_typeof(db->'seeded')='object' then db->'seeded' else '{}' end) || (case when jsonb_typeof(cl->'seeded')='object' then cl->'seeded' else '{}' end));
end $$;

-- o'zgargan elementlarga server vaqti (_t) qo'yish + zaxira (SQL orqali yozishlarni ham qamraydi)
create or replace function app_private.st_content_guard() returns trigger
language plpgsql security definer set search_path to '' as $$
declare ms numeric := floor(extract(epoch from clock_timestamp())*1000); oi jsonb; lost int := 0; lastb timestamptz;
begin
 if new.key <> 'newActionContentV1' or jsonb_typeof(new.data->'items') <> 'object' then return new; end if;
 oi := case when tg_op='UPDATE' and jsonb_typeof(old.data->'items')='object' then old.data->'items' else '{}' end;
 new.data := jsonb_set(new.data,'{items}',(select coalesce(jsonb_object_agg(k,
   case when (v->'_t') is null or (v->>'_t')::numeric > ms + 120000
          or (oi->k is distinct from v and (oi->k->'_t') is not distinct from (v->'_t'))
        then v || jsonb_build_object('_t',ms) else v end),'{}')
   from jsonb_each(new.data->'items') t(k,v)));
 if tg_op='UPDATE' then
  select count(*) into lost from jsonb_object_keys(oi) k where not ((new.data->'items') ? k);
  select max(at) into lastb from app_private.state_backups where key=new.key and note like 'auto:%';
  if lost > 0 or lastb is null or lastb < now() - interval '1 hour' then
   insert into app_private.state_backups(key,data,version,note,at)
    values(old.key, old.data, old.version, 'auto: v'||old.version||case when lost>0 then ' ('||lost||' ta element o‘chdi)' else '' end, now());
   delete from app_private.state_backups where key=new.key and note like 'auto:%'
    and id not in (select id from app_private.state_backups where key=new.key and note like 'auto:%' order by id desc limit 30);
  end if;
 end if;
 return new;
end $$;
drop trigger if exists st_content_guard on app_private.app_state_store;
create trigger st_content_guard before insert or update on app_private.app_state_store
 for each row execute function app_private.st_content_guard();

-- state_put: kontent uchun element darajasida birlashtirish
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
 if p_key = 'newActionContentV1' then nd := app_private.st_content_merge(curdata, p_data);
 else nd := app_private.state_merge(p_key,curdata,p_data); end if;
 if nd = curdata then return cur; end if;   -- o'zgarish yo'q: versiya oshmaydi
 update app_private.app_state_store set data=nd, version=cur+1, updated_at=now(), updated_by=auth.uid() where key=p_key;
 return cur+1;
end $function$;

-- state_del: kontentni ilovadan butunlay o'chirib bo'lmaydi
create or replace function public.state_del(p_key text) returns void
language plpgsql security definer set search_path to '' as $function$
begin
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if p_key = 'newActionContentV1' and auth.uid() is not null then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (app_private.st_ctx()->>'mode')<>'full' and p_key in ('newActionDirectorSharedV1','newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1',
   'newActionDirectorSettingsDemoV1','newActionPayrollDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1','newActionAttendanceV2') then
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 delete from app_private.app_state_store where key=p_key;
end $function$;

revoke all on function app_private.st_content_merge(jsonb,jsonb), app_private.st_content_guard() from public, anon, authenticated;

-- mavjud elementlarga boshlang'ich _t (trigger qo'yadi) va klientlar yangi nusxani olishi uchun versiya +1
update app_private.app_state_store set version=version+1, updated_at=now() where key='newActionContentV1';
