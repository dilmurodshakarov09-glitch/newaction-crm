-- 2026-12-teacher-pay.sql ni qaytaradi: production'dagi 2026-12-29 gacha bo'lgan ta'riflar (= 2026-12-role-scope.sql). Ma'lumotga tegmaydi.
begin;
CREATE OR REPLACE FUNCTION app_private.state_acl_json()
 RETURNS jsonb
 LANGUAGE sql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
 select case
  when app_private.current_role() in ('super_admin','manager','branch_admin','admin') then jsonb_build_object('role',app_private.current_role(),'all',true,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role()='supporter' then jsonb_build_object('role','supporter','all',false,'deny',jsonb_build_array('newActionStaffRegistryV1'),
   'rw',jsonb_build_array('newActionSupporterV1','newActionAttendanceV2','newActionAttendanceDemo','newActionTasksV2','newActionSupBookingsV1'),
   'ro',jsonb_build_array('newActionDirectorSharedV1','newActionDirectorSettingsDemoV1','newActionHolidaysV1','newActionKidsV1','newActionStudentOutcomesV1',
     'newActionStaffRatingPubV1','newActionPayrollDemoV1','newActionFinanceMockV1','newActionPayAdjustV1','newActionEmployeeRoadmapDemoV1'),
   'prefix_ro',jsonb_build_array('newActionDemo'))
  when app_private.current_role()='marketing' then jsonb_build_object('role','marketing','all',false,'deny',jsonb_build_array('newActionStaffRegistryV1'),'rw','[]'::jsonb,'ro','[]'::jsonb)
  when app_private.current_role()='teacher' then jsonb_build_object('role','teacher','all',false,'deny','[]'::jsonb,
   'rw',jsonb_build_array('newActionDirectorSharedV1','newActionStudentAppV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionWordTestV1','newActionKidsV1','newActionAttendanceV2','newActionAttendanceDemo','newActionTeacherObsV1','newActionTeacherReviewV1','newActionWorkAttachmentsV1','newActionWordlistV1','newActionNoticesV1','newActionTasksV2','newActionSpeakAudioV1'),
   'ro',jsonb_build_array('newActionContentV1','newActionHolidaysV1','newActionDirectorSettingsDemoV1','newActionSupporterV1','newActionLedgerEditsV1','newActionEmployeeRoadmapDemoV1','newActionStaffRatingPubV1'),
   'prefix_ro',jsonb_build_array('newActionDemo'))
  else jsonb_build_object('role',coalesce(app_private.current_role(),''),'all',false,'deny','[]'::jsonb,'rw','[]'::jsonb,'ro','[]'::jsonb)
 end $function$;
CREATE OR REPLACE FUNCTION app_private.state_view(k text, d jsonb)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO ''
AS $function$
declare c jsonb := app_private.st_ctx(); m text := c->>'mode'; b text := c->>'b'; reals jsonb := c->'reals'; sc jsonb; vp text[]; vg text[]; sids text[]; rid text; nm text; res jsonb;
begin
 if m='full' or d is null then return d; end if;
 if k='newActionStaffRegistryV1' and jsonb_typeof(d->'list')='array' then
  d := jsonb_set(d,'{list}',(select coalesce(jsonb_agg(case when m='branch' and c->>'r'='manager' and lower(btrim(coalesce(x->>'branch','')))=b then x else x - 'pin' end order by o),'[]')
    from jsonb_array_elements(d->'list') with ordinality t(x,o)));
 end if;
 if m='mk' then return null; end if;
 if m in ('teacher','sup') then
  rid := case when m='teacher' then coalesce(c->>'tid','') else coalesce(c->>'rid','') end; nm := coalesce(c->>'nm','');
  if k in ('newActionAttendanceV2','newActionAttendanceDemo') then return app_private.st_rs_own_records(d,rid); end if;
  if k='newActionTasksV2' then return app_private.st_rs_tasks_view(d,rid); end if;
  if k='newActionEmployeeRoadmapDemoV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'assignments',(select coalesce(jsonb_object_agg(kk,vv),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(d->'assignments')='object' then d->'assignments' else '{}' end) t(kk,vv)
     where kk = (case when m='teacher' then 'teacher|' else 'supporter|' end)||nm));
  end if;
  if k in ('newActionDirectorSharedV1','newActionKidsV1','newActionStudentAppV1','newActionWordTestV1','newActionWordlistV1','newActionStudentWorksV1','newActionStudentOutcomesV1','newActionNoticesV1','newActionLedgerEditsV1') then
   sc := app_private.st_rs_scope(case when k='newActionDirectorSharedV1' then d else (select s.data from app_private.app_state_store s where s.key='newActionDirectorSharedV1') end, c);
   vg := array(select jsonb_array_elements_text(sc->'g')); vp := array(select jsonb_array_elements_text(sc->'p'));
  end if;
  if k='newActionDirectorSharedV1' then return app_private.st_rs_ds_view(d, sc, m='sup'); end if;
  if jsonb_typeof(d)='object' then
   if k in ('newActionStudentAppV1','newActionWordTestV1') then
    res := app_private.st_rs_put(d,'u',case when d ? 'u' then app_private.st_keymap_view(d->'u',vp) end);
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
   if k='newActionKidsV1' then
    res := app_private.st_rs_put(d,'daily',case when d ? 'daily' then app_private.st_keymap_view(d->'daily',vp) end);
    res := app_private.st_rs_put(res,'grades',app_private.st_rs_part_view(d->'grades','group',vg,null,null));
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
   if k='newActionStudentOutcomesV1' then
    res := app_private.st_rs_put(d,'finalExams',app_private.st_rs_part_view(d->'finalExams','group',vg,null,null));
    res := app_private.st_rs_put(res,'examRating',app_private.st_rs_part_view(d->'examRating','group',vg,null,null));
    return case when m='teacher' then res || jsonb_build_object('_scope',sc) else res end;
   end if;
  end if;
  if m='teacher' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   if k='newActionWordlistV1' then return app_private.st_rs_put(d,'u',case when d ? 'u' then app_private.st_keymap_view(d->'u',vp || case when rid<>'' then array['T'||rid] else '{}'::text[] end) end) || jsonb_build_object('_scope',sc); end if;
   if k='newActionStudentWorksV1' then return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','group',vg,null,null)) || jsonb_build_object('_scope',sc); end if;
   if k='newActionNoticesV1' then return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','group',vg,'teacher',array[nm])) || jsonb_build_object('_scope',sc); end if;
   if k='newActionSupporterV1' then
    return app_private.st_rs_put(d,'people',(select coalesce(jsonb_object_agg(kk, jsonb_build_object('obs',coalesce((select jsonb_agg(ob order by oo) from jsonb_array_elements(case when jsonb_typeof(vv->'obs')='array' then vv->'obs' else '[]' end) with ordinality t2(ob,oo)
       where nm<>'' and coalesce(ob->>'teacher','')=nm),'[]'::jsonb))),'{}'::jsonb) from jsonb_each(case when jsonb_typeof(d->'people')='object' then d->'people' else '{}' end) t(kk,vv)));
   end if;
   if k='newActionLedgerEditsV1' then return app_private.st_keymap_view(d,array(select x from jsonb_object_keys(d) x where split_part(x,'|',2) = any(vp))); end if;
   return d;
  end if;
  -- supporter
  if k='newActionSupporterV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'people',case when rid<>'' and jsonb_typeof(d->'people')='object' and (d->'people') ? rid then jsonb_build_object(rid,d->'people'->rid) else '{}'::jsonb end);
  end if;
  if k='newActionPayrollDemoV1' then
   if jsonb_typeof(d)<>'object' then return null; end if;
   return jsonb_build_object('salaryVisibility',d->'salaryVisibility','approvals',coalesce((select jsonb_agg(a || jsonb_build_object('rows',r.rows) order by o)
     from jsonb_array_elements(case when jsonb_typeof(d->'approvals')='array' then d->'approvals' else '[]' end) with ordinality t(a,o)
     cross join lateral (select jsonb_agg(x) rows from jsonb_array_elements(case when jsonb_typeof(a->'rows')='array' then a->'rows' else '[]' end) x where nm<>'' and coalesce(x->>'name','')=nm) r
     where r.rows is not null),'[]'::jsonb));
  end if;
  if k='newActionFinanceMockV1' then
   if jsonb_typeof(d)<>'object' then return null; end if;
   return jsonb_build_object('payroll',coalesce(app_private.st_rs_part_view(d->'payroll','name',array[nm],null,null),'[]'::jsonb),
    'expenses',coalesce(app_private.st_rs_part_view(d->'expenses','payrollWorker',array[nm],null,null),'[]'::jsonb),'payments','[]'::jsonb,'debts','[]'::jsonb);
  end if;
  if k='newActionPayAdjustV1' then return coalesce(app_private.st_rs_part_view(case when jsonb_typeof(d)='array' then d else '[]' end,'worker',array[nm],null,null),'[]'::jsonb); end if;
  if k='newActionSupBookingsV1' then
   if jsonb_typeof(d)<>'object' then return d; end if;
   return app_private.st_rs_put(d,'items',app_private.st_rs_part_view(d->'items','sup',array[rid],null,null));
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
drop function if exists app_private.st_rs_pay_view(text,jsonb,text,text);
commit;
