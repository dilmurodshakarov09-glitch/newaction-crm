-- 2026-12-role-scope.sql ni qaytarish: st_ctx, state_acl_json, state_can, state_view, state_merge, state_del
-- 2026-12-22 dagi production holatiga qaytadi (matnlar production'dan olingan), yangi yordamchi funksiyalar o'chiriladi.
begin;
CREATE OR REPLACE FUNCTION app_private.st_ctx()
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare jr text := coalesce(current_setting('request.jwt.claims',true),'')::text; cr text; r text; bid uuid; nm text; bn text; ph text; tid text;
begin
 cr := case when jr='' then null else (jr::jsonb)->>'role' end;
 if cr is null or cr not in ('anon','authenticated') then return '{"mode":"full"}'; end if;
 select p.role::text, p.branch_id, p.full_name, p.phone into r, bid, nm, ph from public.profiles p where p.id=(select auth.uid()) and p.active;
 if r is null then return '{"mode":"none"}'; end if;
 if r='super_admin' then return '{"mode":"full"}'; end if;
 if r='teacher' then
  ph := right(regexp_replace(coalesce(ph,''),'\D','','g'),9);
  if length(ph)=9 then
   select x->>'id' into tid from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
    where s.key='newActionStaffRegistryV1' and coalesce(x->>'role','') ~* 'o.qituvchi'
      and right(regexp_replace(coalesce(x->>'phone',''),'\D','','g'),9)=ph
    order by (coalesce(x->>'status','') in ('Arxiv','Nofaol','Bo‘shatilgan','O‘chirilgan')) limit 1;
  end if;
  return jsonb_build_object('mode','teacher','t',lower(btrim(coalesce(nm,''))),'tid',coalesce(tid,''));
 end if;
 if r in ('manager','branch_admin','admin') and bid is not null then
  select lower(btrim(b.name)) into bn from public.branches b where b.id=bid;
  if bn is not null then return jsonb_build_object('mode','branch','r',r,'b',bn,'reals',(select coalesce(jsonb_agg(lower(btrim(name))),'[]'::jsonb) from public.branches)); end if;
 end if;
 return '{"mode":"staff"}';
end $function$;

CREATE OR REPLACE FUNCTION app_private.state_acl_json()
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
 select case
  when app_private.current_role() in ('super_admin','manager','branch_admin','admin') then jsonb_build_object('role',app_private.current_role(),'all',true,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role() in ('supporter','marketing') then jsonb_build_object('role',app_private.current_role(),'all',true,'deny',jsonb_build_array('newActionStaffRegistryV1'),'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role()='teacher' then jsonb_build_object('role','teacher','all',false,'deny','[]'::jsonb,
   'rw',jsonb_build_array('newActionDirectorSharedV1','newActionStudentAppV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionWordTestV1','newActionKidsV1','newActionAttendanceV2','newActionAttendanceDemo','newActionTeacherObsV1','newActionTeacherReviewV1','newActionWorkAttachmentsV1','newActionWordlistV1','newActionNoticesV1','newActionTasksV2','newActionSpeakAudioV1'),
   'ro',jsonb_build_array('newActionContentV1','newActionHolidaysV1','newActionDirectorSettingsDemoV1','newActionSupporterV1','newActionLedgerEditsV1','newActionEmployeeRoadmapDemoV1','newActionStaffRatingPubV1'),
   'prefix_rw',jsonb_build_array('newActionDemo'))
  else jsonb_build_object('role',coalesce(app_private.current_role(),''),'all',false,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
 end $function$;

CREATE OR REPLACE FUNCTION app_private.state_can(k text, w boolean)
 RETURNS boolean
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare a jsonb := app_private.state_acl_json();
begin
 if (a->'deny') ? k then return false; end if;
 if (a->>'all')::boolean then return true; end if;
 if (a->'rw') ? k then return true; end if;
 if exists(select 1 from jsonb_array_elements_text(coalesce(a->'prefix_rw','[]'::jsonb)) p where k like p||'%') then return true; end if;
 if not w and (a->'ro') ? k then return true; end if;
 return false;
end $function$;

CREATE OR REPLACE FUNCTION public.state_del(p_key text)
 RETURNS void
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO ''
AS $function$
begin
 if not app_private.state_can(p_key,true) then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if p_key = 'newActionContentV1' and auth.uid() is not null then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 if (app_private.st_ctx()->>'mode')<>'full' and p_key in ('newActionDirectorSharedV1','newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1',
   'newActionDirectorSettingsDemoV1','newActionPayrollDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1','newActionAttendanceV2') then
  raise exception 'Ruxsat yo‘q' using errcode='42501';
 end if;
 delete from app_private.app_state_store where key=p_key;
end $function$;

CREATE OR REPLACE FUNCTION app_private.state_merge(k text, db jsonb, cl jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; sids text[]; out jsonb;
begin
 if m='full' then return cl; end if;
 out := cl;
 if m='teacher' then
  if k='newActionDirectorSharedV1' then return app_private.st_ds_merge_teacher(db,cl,c->>'t'); end if;
  return cl;
 end if;
 if m='branch' then
  if k='newActionDirectorSharedV1' then return app_private.st_ds_merge_branch(db,cl,b,reals); end if;
  if k='newActionFinanceMockV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object(
    'payments',app_private.st_brarr_merge(db->'payments',cl->'payments',b,reals,true),'expenses',app_private.st_brarr_merge(db->'expenses',cl->'expenses',b,reals,true),
    'debts',app_private.st_brarr_merge(db->'debts',cl->'debts',b,reals,true),'payroll',app_private.st_brarr_merge(db->'payroll',cl->'payroll',b,reals,true));
  elsif k='newActionDirectorLeadsDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('leads',app_private.st_brarr_merge_add(db->'leads',cl->'leads',b,reals),'deleted',app_private.st_brarr_merge(db->'deleted',cl->'deleted',b,reals,true));
  elsif k='newActionStaffRegistryV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('list',app_private.st_brarr_merge(db->'list',cl->'list',b,reals,false),'history',app_private.st_brarr_merge(db->'history',cl->'history',b,reals,true));
  elsif k='newActionDirectorSettingsDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('rooms',app_private.st_brarr_merge(db->'rooms',cl->'rooms',b,reals,true),'holidays',app_private.st_brarr_merge(db->'holidays',cl->'holidays',b,reals,true),
    'branchCourses',app_private.st_brmap_merge(db->'branchCourses',cl->'branchCourses',b,reals),'branchGeo',app_private.st_brmap_merge(db->'branchGeo',cl->'branchGeo',b,reals));
  elsif k='newActionPayrollDemoV1' then
   out := coalesce(db,'{}') || cl || jsonb_build_object('approvals',app_private.st_brarr_merge(db->'approvals',cl->'approvals',b,reals,true));
  elsif k in ('newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1') then
   sc := app_private.st_ds_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),b,reals);
   vp := array(select jsonb_array_elements_text(sc->'vp'));
   if k='newActionStudentLedgerV1' then out := coalesce(db,'{}') || cl || jsonb_build_object('by',app_private.st_keymap_merge(db->'by',cl->'by',vp));
   elsif k='newActionStudentAppV1' then out := coalesce(db,'{}') || cl || jsonb_build_object('u',app_private.st_keymap_merge(db->'u',cl->'u',vp));
   else out := app_private.st_keymap_merge(db,cl,array(select x from jsonb_object_keys(coalesce(db,'{}') || coalesce(cl,'{}')) x where split_part(x,'|',2) = any(vp)));
   end if;
  elsif k='newActionAttendanceV2' then
   select coalesce(array_agg(left(x->>'id',8)),'{}') into sids from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
    where s.key='newActionStaffRegistryV1' and app_private.st_brvis(x,b,reals);
   out := coalesce(db,'{}') || cl || jsonb_build_object(
    'records',app_private.st_keymap_merge(db->'records',cl->'records',array(select x from jsonb_object_keys(coalesce(db->'records','{}') || coalesce(cl->'records','{}')) x where split_part(x,'|',1) = any(sids))),
    'schedules',app_private.st_keymap_merge(db->'schedules',cl->'schedules',sids));
  end if;
 end if;
 if k='newActionStaffRegistryV1' and jsonb_typeof(out->'list')='array' then
  out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when not (x ? 'pin') and d.pin is not null then x || jsonb_build_object('pin',d.pin) else x end order by o),'[]')
    from jsonb_array_elements(out->'list') with ordinality t(x,o)
    left join lateral (select y->'pin' pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  if not (m='branch' and c->>'r'='manager') then
   out := jsonb_set(out,'{list}',(select coalesce(jsonb_agg(case when d.found then (x - 'pin') || coalesce(d.pin,'{}') else x - 'pin' end order by o),'[]')
     from jsonb_array_elements(out->'list') with ordinality t(x,o)
     left join lateral (select true found, case when y ? 'pin' then jsonb_build_object('pin',y->'pin') end pin from jsonb_array_elements(coalesce(db->'list','[]')) y where y->>'id'=x->>'id' limit 1) d on true));
  end if;
 end if;
 return out;
end $function$;

CREATE OR REPLACE FUNCTION app_private.state_view(k text, d jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; vg text[]; sids text[];
begin
 if m='full' or d is null then return d; end if;
 if k='newActionStaffRegistryV1' and jsonb_typeof(d->'list')='array' then
  d := jsonb_set(d,'{list}',(select coalesce(jsonb_agg(case when m='branch' and c->>'r'='manager' and lower(btrim(coalesce(x->>'branch','')))=b then x else x - 'pin' end order by o),'[]')
    from jsonb_array_elements(d->'list') with ordinality t(x,o)));
 end if;
 if m='teacher' then
  if k='newActionDirectorSharedV1' and jsonb_typeof(d->'people')='array' then
   d := jsonb_set(d,'{people}',(select coalesce(jsonb_agg(x - 'pin' order by o),'[]') from jsonb_array_elements(d->'people') with ordinality t(x,o)));
  end if;
  return d;
 end if;
 if m<>'branch' then return d; end if;
 if k='newActionDirectorSharedV1' then return app_private.st_ds_view(d,b,reals); end if;
 if k='newActionFinanceMockV1' then
  return d || jsonb_build_object('payments',(select case when jsonb_typeof(d->'payments')<>'array' then d->'payments' else coalesce(jsonb_agg(
     case when app_private.st_brvis(x,b,reals) then x else (select coalesce(jsonb_object_agg(kk,vv),'{}') from jsonb_each(x) t2(kk,vv) where kk = any(array['id','date','createdAt','amount','branch','group'])) end order by o),'[]') end
     from jsonb_array_elements(case when jsonb_typeof(d->'payments')='array' then d->'payments' else '[]' end) with ordinality t(x,o)),'expenses',app_private.st_brarr_view(d->'expenses',b,reals),
   'debts',app_private.st_brarr_view(d->'debts',b,reals),'payroll',app_private.st_brarr_view(d->'payroll',b,reals));
 end if;
 if k='newActionDirectorLeadsDemoV1' then
  return d || jsonb_build_object('leads',d->'leads','deleted',app_private.st_brarr_view(d->'deleted',b,reals));
 end if;
 if k='newActionStaffRegistryV1' then
  return d || jsonb_build_object('list',app_private.st_brarr_view(d->'list',b,reals),'history',app_private.st_brarr_view(d->'history',b,reals));
 end if;
 if k='newActionDirectorSettingsDemoV1' then
  return d || jsonb_build_object('rooms',app_private.st_brarr_view(d->'rooms',b,reals),'holidays',app_private.st_brarr_view(d->'holidays',b,reals),
   'branchCourses',app_private.st_brmap_view(d->'branchCourses',b,reals),'branchGeo',app_private.st_brmap_view(d->'branchGeo',b,reals));
 end if;
 if k='newActionPayrollDemoV1' then return d || jsonb_build_object('approvals',app_private.st_brarr_view(d->'approvals',b,reals)); end if;
 if k in ('newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStudentAppV1') then
  sc := app_private.st_ds_scope((select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1'),b,reals);
  vp := array(select jsonb_array_elements_text(sc->'vp'));
  if k='newActionStudentLedgerV1' then return d || jsonb_build_object('by',app_private.st_keymap_view(d->'by',vp)); end if;
  if k='newActionStudentAppV1' then return d || jsonb_build_object('u',app_private.st_keymap_view(d->'u',vp)); end if;
  return app_private.st_keymap_view(d,array(select x from jsonb_object_keys(d) x where split_part(x,'|',2) = any(vp)));
 end if;
 if k='newActionAttendanceV2' then
  select coalesce(array_agg(left(x->>'id',8)),'{}') into sids from app_private.app_state_store s, jsonb_array_elements(coalesce(s.data->'list','[]')) x
   where s.key='newActionStaffRegistryV1' and app_private.st_brvis(x,b,reals);
  return d || jsonb_build_object('records',app_private.st_keymap_view(d->'records',array(select x from jsonb_object_keys(coalesce(d->'records','{}')) x where split_part(x,'|',1) = any(sids))),
   'schedules',app_private.st_keymap_view(d->'schedules',sids));
 end if;
 return d;
end $function$;

-- App_state dan tashqari yo'llar (production matni, 2026-12-22)
CREATE OR REPLACE FUNCTION public.rating_board(p_month text)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare me text; ok boolean;
begin
 if p_month is null or p_month !~ '^[0-9]{4}-[0-9]{2}$' then raise exception 'oy noto''g''ri'; end if;
 select true into ok from public.profiles where id=(select auth.uid()) and active;
 if not coalesce(ok,false) then raise exception 'ruxsat yo''q'; end if;
 begin me := app_private.student_pid()::text; exception when others then me := null; end;
 return (select coalesce(jsonb_agg(jsonb_build_object('name',r.name,'group',r.grp,'branch',r.branch,'teacher',r.teacher,'dir',r.direction,'pts',r.pts,'me',(me is not null and r.pid=me)) order by r.pts desc, r.name),'[]'::jsonb)
   from app_private.rating_rows(p_month) r);
end $function$;
CREATE OR REPLACE FUNCTION public.rating_stamp()
 RETURNS text
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare ok boolean;
begin
 select true into ok from public.profiles where id=(select auth.uid()) and active;
 if not coalesce(ok,false) then raise exception 'ruxsat yo''q'; end if;
 return (select coalesce(string_agg(s.key||':'||s.version, ',' order by s.key),'')
           from app_private.app_state_store s
          where s.key in ('newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1','newActionStudentWorksV1','newActionDirectorSharedV1'));
end $function$;
CREATE OR REPLACE FUNCTION public.staff_directory()
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare d jsonb;
begin
 if app_private.current_role() is null or app_private.current_role()='student' then raise exception 'Ruxsat yo‘q' using errcode='42501'; end if;
 select data into d from app_private.app_state_store where key='newActionStaffRegistryV1';
 if d is null then return null; end if;
 return jsonb_set(d,'{list}',coalesce((select jsonb_agg(x - 'pin') from jsonb_array_elements(d->'list') x),'[]'::jsonb)) - 'history';
end $function$;
CREATE OR REPLACE FUNCTION app_private.staff_for(b uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$ select coalesce(app_private.current_role() in ('branch_admin','manager','admin','supporter','marketing') and (app_private.current_branch() is null or app_private.current_branch()=b),false) $function$;
CREATE OR REPLACE FUNCTION app_private.office_for(b uuid)
 RETURNS boolean
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$ select coalesce(app_private.current_role() in ('branch_admin','manager','admin','supporter') and (app_private.current_branch() is null or app_private.current_branch()=b),false) $function$;

drop function if exists app_private.st_rs_scope(jsonb,jsonb);
drop function if exists app_private.st_rs_part_view(jsonb,text,text[],text,text[]);
drop function if exists app_private.st_rs_ident(jsonb);
drop function if exists app_private.st_rs_part_merge(jsonb,jsonb,text,text[],text,text[],text[]);
drop function if exists app_private.st_rs_deep(jsonb,jsonb);
drop function if exists app_private.st_rs_keymap_upsert(jsonb,jsonb,text[],text[]);
drop function if exists app_private.st_rs_own_records(jsonb,text);
drop function if exists app_private.st_rs_tasks_view(jsonb,text);
drop function if exists app_private.st_rs_tasks_merge(jsonb,jsonb,text);
drop function if exists app_private.st_rs_ds_view(jsonb,jsonb,boolean);
drop function if exists app_private.st_rs_put(jsonb,text,jsonb);
commit;
