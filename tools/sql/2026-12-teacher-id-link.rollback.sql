-- 2026-12-teacher-id-link.sql ni qaytarish: st_ctx 'tid'siz, st_ds_merge_teacher faqat ism bo'yicha.
CREATE OR REPLACE FUNCTION app_private.st_ctx()
 RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path TO ''
AS $function$
declare jr text := coalesce(current_setting('request.jwt.claims',true),'')::text; cr text; r text; bid uuid; nm text; bn text;
begin
 cr := case when jr='' then null else (jr::jsonb)->>'role' end;
 if cr is null or cr not in ('anon','authenticated') then return '{"mode":"full"}'; end if;
 select p.role::text, p.branch_id, p.full_name into r, bid, nm from public.profiles p where p.id=(select auth.uid()) and p.active;
 if r is null then return '{"mode":"none"}'; end if;
 if r='super_admin' then return '{"mode":"full"}'; end if;
 if r='teacher' then return jsonb_build_object('mode','teacher','t',lower(btrim(coalesce(nm,'')))); end if;
 if r in ('manager','branch_admin','admin') and bid is not null then
  select lower(btrim(b.name)) into bn from public.branches b where b.id=bid;
  if bn is not null then return jsonb_build_object('mode','branch','r',r,'b',bn,'reals',(select coalesce(jsonb_agg(lower(btrim(name))),'[]'::jsonb) from public.branches)); end if;
 end if;
 return '{"mode":"staff"}';
end $function$;

DROP FUNCTION IF EXISTS app_private.st_ds_merge_teacher(jsonb, jsonb, text);
CREATE FUNCTION app_private.st_ds_merge_teacher(db jsonb, cl jsonb, t text)
 RETURNS jsonb LANGUAGE plpgsql IMMUTABLE SET search_path TO ''
AS $function$
begin
 return app_private.st_ds_merge_teacher(db, cl, t, null);
end $function$;
-- 4 argumentli funksiya tid=null bilan eski xatti-harakatni beradi; uni o'chirish shart emas.
