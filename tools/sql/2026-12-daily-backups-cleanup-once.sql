-- ============================================================================
-- BIR MARTALIK, 2026-12-19 16:06 UTC da production'da BAJARILGAN — qayta ishga tushirmang
-- (82 tasi tekshiruvi tufayli endi baribir xato bilan to'xtaydi va hech narsani o'zgartirmaydi).
-- daily_backups dan 15–17-dekabrdagi qo'lda olingan darslar banki nusxalarini olib tashlash va
-- jadvalni siqish. DELETE + VACUUM FULL o'rniga: qoladigan qatorlar vaqtinchalik jadvalga olinadi,
-- TRUNCATE, qaytariladi. Sabab: bepul tarifda ~3 MB li toast qatorlarni DELETE qilish diskni to'ldirib,
-- bazani qayta ishga tushirdi (15:36–15:50 UTC uzilish). Natija: baza 766 MB -> 116 MB,
-- jadval 685 MB -> 36 MB, 497 qator bayt-ba-bayt saqlandi. Shu usul boshqa katta tozalashlar uchun namuna.
-- ============================================================================
begin;
set local lock_timeout = '15s';
set local statement_timeout = '10min';
lock table app_private.daily_backups in access exclusive mode;

create temp table _keep on commit drop as
  select id, taken_at, kind, key, data, version
  from app_private.daily_backups
  where (key = 'newActionContentV1' and kind <> 'app_state' and taken_at < '2026-12-18') is not true;

do $$
declare v_total bigint; v_keep bigint; v_del bigint;
begin
  select count(*) into v_total from app_private.daily_backups;
  select count(*) into v_keep  from _keep;
  select count(*) into v_del   from app_private.daily_backups
   where key = 'newActionContentV1' and kind <> 'app_state' and taken_at < '2026-12-18';
  if v_del <> 82 or v_keep + v_del <> v_total then
    raise exception 'tekshiruv-1 xato: total=% keep=% del=%', v_total, v_keep, v_del;
  end if;
  perform set_config('na.keep_n', v_keep::text, true);
  perform set_config('na.keep_fp', (
    select md5(string_agg(id || '|' || taken_at || '|' || kind || '|' || coalesce(key, '~') || '|'
                          || coalesce(md5(data::text), '~') || '|' || coalesce(version::text, '~'), ',' order by id))
    from _keep), true);
end $$;

truncate app_private.daily_backups;

insert into app_private.daily_backups (id, taken_at, kind, key, data, version)
  select id, taken_at, kind, key, data, version from _keep order by id;

do $$
declare v_n bigint; v_fp text;
begin
  select count(*),
         md5(string_agg(id || '|' || taken_at || '|' || kind || '|' || coalesce(key, '~') || '|'
                        || coalesce(md5(data::text), '~') || '|' || coalesce(version::text, '~'), ',' order by id))
    into v_n, v_fp
  from app_private.daily_backups;
  if v_n::text <> current_setting('na.keep_n') or v_fp <> current_setting('na.keep_fp') then
    raise exception 'tekshiruv-2 xato: n=% (kutilgan %), fp mos emas', v_n, current_setting('na.keep_n');
  end if;
end $$;

commit;
