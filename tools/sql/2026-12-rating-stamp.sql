-- ============================================================================
-- Onlayn reyting (2026-12-21): public.rating_stamp() — reyting hisobiga kiradigan kalitlarning versiyalari.
-- O'quvchi/o'qituvchi paneli reyting ochiq turganda har 10–15 s shu arzon so'rovni yuboradi; qiymat o'zgarsagina
-- og'irroq public.rating_board(oy) qayta olinadi. Ma'lumot qaytarmaydi (faqat versiya raqamlari).
-- Qaytarish: 2026-12-rating-stamp.rollback.sql
-- ============================================================================
create or replace function public.rating_stamp()
returns text language plpgsql stable security definer set search_path to '' as $$
declare ok boolean;
begin
 select true into ok from public.profiles where id=(select auth.uid()) and active;
 if not coalesce(ok,false) then raise exception 'ruxsat yo''q'; end if;
 return (select coalesce(string_agg(s.key||':'||s.version, ',' order by s.key),'')
           from app_private.app_state_store s
          where s.key in ('newActionStudentAppV1','newActionKidsV1','newActionStudentOutcomesV1','newActionStudentWorksV1','newActionDirectorSharedV1'));
end $$;
revoke all on function public.rating_stamp() from public, anon;
grant execute on function public.rating_stamp() to authenticated;
