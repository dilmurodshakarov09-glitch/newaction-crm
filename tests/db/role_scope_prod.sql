-- Production'dagi (2026-12-22) st_merge / st_ds_view / st_ds_merge_branch / state_acl matnlari: repo migratsiyalaridan keyingi tuzatishlar.
-- Faqat test uchun (tests/db/role_scope_test.py).
set check_function_bodies=off;
CREATE OR REPLACE FUNCTION app_private.st_merge(db jsonb, cl jsonb, dbvis boolean[], clok boolean[], can_add boolean, can_del boolean, allow text[], idf text DEFAULT 'id'::text)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare out jsonb[] := '{}'; i int; n int; x jsonb; r jsonb; cm jsonb; dbids jsonb; keep jsonb;
begin
 db := case when jsonb_typeof(db)='array' then db else '[]'::jsonb end;
 cl := case when jsonb_typeof(cl)='array' then cl else '[]'::jsonb end;
 select coalesce(jsonb_object_agg(e->>idf, jsonb_build_object('e',e,'ok',coalesce(clok[o::int],false))),'{}') into cm
   from jsonb_array_elements(cl) with ordinality t(e,o) where e->>idf is not null;
 select coalesce(jsonb_object_agg(e->>idf, true),'{}') into dbids from jsonb_array_elements(db) e where e->>idf is not null;
 n := jsonb_array_length(db);
 for i in 0..n-1 loop
  x := db->i;
  if not coalesce(dbvis[i+1],false) then out := out || x; continue; end if;
  if x->>idf is null then
   if not can_del then out := out || x; end if;
   continue;
  end if;
  r := cm->(x->>idf);
  if r is null then
   if not can_del then out := out || x; end if;
  elsif not (r->>'ok')::boolean then out := out || x;
  elsif allow is null then out := out || (r->'e');
  else
   select coalesce(jsonb_object_agg(k,v),'{}'::jsonb) into keep from jsonb_each(r->'e') t(k,v) where k = any(allow);
   out := out || ((x - allow) || keep);
  end if;
 end loop;
 if can_add then
  out := out || coalesce((select array_agg(e order by o) from jsonb_array_elements(cl) with ordinality t(e,o)
     where coalesce(clok[o::int],false) and (e->>idf is null or not (dbids ? (e->>idf)))),'{}');
 end if;
 return coalesce(to_jsonb(out),'[]'::jsonb);
end $function$;

CREATE OR REPLACE FUNCTION app_private.st_ds_view(ds jsonb, b text, reals jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare sc jsonb := app_private.st_ds_scope(ds,b,reals);
begin
 return ds || jsonb_build_object(
  'groups',coalesce(ds->'groups','[]'),
  'enrollments',(select coalesce(jsonb_agg(case when (sc->'ve') ? (e->>'id') then e else e - array['balance','payPromise','payPromiseBy','discount','discountNote','payments'] end order by o),'[]')
     from jsonb_array_elements(coalesce(ds->'enrollments','[]')) with ordinality t(e,o)),
  'people',(select coalesce(jsonb_agg(case when (sc->'vp') ? (p->>'id') then p else p - 'pin' end order by o),'[]') from jsonb_array_elements(coalesce(ds->'people','[]')) with ordinality t(p,o)),
  'events',(select coalesce(jsonb_agg(v order by o),'[]') from jsonb_array_elements(coalesce(ds->'events','[]')) with ordinality t(v,o) where app_private.st_ev_vis(v,b,reals,sc)));
end $function$;

CREATE OR REPLACE FUNCTION app_private.st_ds_merge_branch(db jsonb, cl jsonb, b text, reals jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 IMMUTABLE
 SET search_path TO ''
AS $function$
declare sc jsonb; g jsonb; e jsonb; p jsonb; v jsonb; vg_new text[]; hg text[]; allg text[]; dbe text[]; dbv text[];
begin
 db := coalesce(db,'{}'); sc := app_private.st_ds_scope(db,b,reals);
 select array(select jsonb_array_elements_text(sc->'hg')) into hg;
 g := app_private.st_brarr_merge(db->'groups', cl->'groups', b, reals, false, 'name');
 select coalesce(array_agg(x->>'name'),'{}') into vg_new from jsonb_array_elements(g) x where app_private.st_brvis(x,b,reals);
 select coalesce(array_agg(x->>'name'),'{}') into allg from jsonb_array_elements(g) x;
 select coalesce(array_agg(x->>'id'),'{}') into dbe from jsonb_array_elements(coalesce(db->'enrollments','[]')) x where x->>'id' is not null;
 e := app_private.st_merge(db->'enrollments', cl->'enrollments',
   (select coalesce(array_agg((sc->'ve') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'enrollments','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(case when x->>'id' = any(dbe) then x->>'group' = any(vg_new) else x->>'group' = any(allg) end order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'enrollments')='array' then cl->'enrollments' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 e := (select coalesce(jsonb_agg(case when not (x->>'id' = any(dbe)) and not (x->>'group' = any(vg_new))
          then (x - array['payPromise','payPromiseBy','discount','discountNote','payments']) || '{"balance":0}' else x end order by o),'[]')
       from jsonb_array_elements(e) with ordinality t(x,o));
 p := app_private.st_merge(db->'people', cl->'people',
   (select coalesce(array_agg((sc->'vp') ? (x->>'id') order by o),'{}') from jsonb_array_elements(coalesce(db->'people','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(true),'{}') from jsonb_array_elements(case when jsonb_typeof(cl->'people')='array' then cl->'people' else '[]' end)),
   true, true, null);
 p := p || coalesce((select jsonb_agg(x) from jsonb_array_elements(coalesce(db->'people','[]')) x
   where not exists(select 1 from jsonb_array_elements(p) y where y->>'id'=x->>'id')
     and exists(select 1 from jsonb_array_elements(e) z where z->>'personId'=x->>'id')),'[]');
 p := (select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
   from jsonb_array_elements(p) with ordinality t(x,o)
   left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'people','[]')) y where y->>'id'=x->>'id' limit 1) d on true);
 select coalesce(array_agg(x->>'id'),'{}') into dbv from jsonb_array_elements(coalesce(db->'events','[]')) x where x->>'id' is not null;
 v := app_private.st_merge(db->'events', cl->'events',
   (select coalesce(array_agg(app_private.st_ev_vis(x,b,reals,sc) order by o),'{}') from jsonb_array_elements(coalesce(db->'events','[]')) with ordinality t(x,o)),
   (select coalesce(array_agg(not (x->>'id' = any(dbv)) or not ((coalesce(x->>'branch','')<>'' and (reals ? lower(btrim(x->>'branch'))) and lower(btrim(x->>'branch'))<>b) or (coalesce(x->>'group','')<>'' and x->>'group' = any(hg))) order by o),'{}')
      from jsonb_array_elements(case when jsonb_typeof(cl->'events')='array' then cl->'events' else '[]' end) with ordinality t(x,o)),
   true, true, null);
 return db || (coalesce(cl,'{}') - 'groups' - 'enrollments' - 'people' - 'events')
   || jsonb_build_object('groups',g,'enrollments',e,'people',p,'events',v);
end $function$;

CREATE OR REPLACE FUNCTION public.state_acl() RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO '' AS $function$ select app_private.state_acl_json() $function$;
