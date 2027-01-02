-- 2027-01-mk-manager-staff.sql ni qaytarish: state_view va state_merge aynan avvalgi holatga, yangi funksiyalar olib tashlanadi. Ma'lumotga tegmaydi.
-- Avval create-staff ning oldingi versiyasini qo'ying (git show 34c256f:supabase/functions/create-staff/index.ts); qo'yilmasa ham xavfsiz — marketing so'rovi 403 oladi.
begin;
do $do$
declare r record; d text;
begin
 for r in select * from (values
  ('app_private.state_view(text,jsonb)','lower(btrim(coalesce(x->>''branch'','''')))=b then x else x - ''pin'' end','(lower(btrim(coalesce(x->>''branch'','''')))=b or app_private.st_mk_staff(x,c)) then x else x - ''pin'' end'),
  ('app_private.state_merge(text,jsonb,jsonb)','''history'',app_private.st_brarr_merge(db->''history'',cl->''history'',b,reals,true));','''history'',app_private.st_brarr_merge(db->''history'',cl->''history'',b,reals,true)); out := app_private.st_mk_reg_merge(out,db,cl,c);')
 ) t(fn,old,new) loop
  d := pg_get_functiondef(r.fn::regprocedure);
  if position(r.new in d)>0 then execute replace(d,r.new,r.old); end if;
 end loop;
end $do$;
drop function if exists public.mk_staff_can(text), app_private.st_mk_reg_merge(jsonb,jsonb,jsonb,jsonb), app_private.st_mk_staff(jsonb,jsonb), app_private.st_mk_mgr(jsonb);
commit;
