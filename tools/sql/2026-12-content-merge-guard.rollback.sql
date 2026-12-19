-- Rollback: tools/sql/2026-12-content-merge-guard.sql dan oldingi st_content_merge (2026-12-content-item-merge.sql).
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
revoke all on function app_private.st_content_merge(jsonb,jsonb) from public, anon, authenticated;
drop function if exists app_private.st_ct_pick(jsonb,jsonb);
drop function if exists app_private.st_ct_upd(jsonb);
