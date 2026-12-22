-- O'qituvchi roli tayyor xodimlar reytingini (newActionStaffRatingPubV1) o'qiy oladi (faqat o'qish).
-- Reytingni director/manager/admin panellari hisoblab shu kalitga yozadi (o'qituvchi jarima/lid/moliyani o'qiy olmaydi).
-- Qaytarish: 2026-12-teacher-rating-pub.rollback.sql
CREATE OR REPLACE FUNCTION app_private.state_acl_json()
 RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER SET search_path TO ''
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
