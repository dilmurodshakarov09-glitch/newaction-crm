-- Darslar banki (newActionContentV1): 2026-12-19 07:30 dagi v301 yozuvida standart darslar bilan bosilgan darslarni
-- v299 avto-zaxirasidan (app_private.state_backups, id=106, 'auto: v299') tiklash.
--
-- QO'LLANGAN: 2026-12-19 12:23 UTC, egasi (Dilmurod) tasdig'i bilan: v301 -> v302, zaxiralar id 107 (guard oldidan), 108, 109.
-- Qayta ishga tushirilmasin (0-qadam versiya 301 bo'lmasa to'xtatadi).
-- Tartib: 1) 2026-12-content-merge-guard.sql  2) shu fayl  3) yangi director.html (deploy).
-- Guard'siz tiklansa, ochiq qolgan eski director oynasi (8081227) darslarni yana standartga qaytarishi mumkin.
--
-- Nima tiklanadi (v299 bilan v301 solishtirildi, 2026-12-19, faqat o'qish so'rovlari bilan):
--  A) 29 ta dars — mazmuni qaytgan:
--     22 ta Pre-Intermediate Writing 1/2 (M2–M12): 2026-12-18 14:32 dagi mavzu/updatedAt (2 tasida img ham);
--     7 ta Pre-Intermediate Listening: M3 L2 8→5, M4 L2 10→5, M7 L2 15→10, M9 L1 16→10, M9 L2 14→10, M10 L1 16→10, M10 L2 14→10 savol.
--  B) 18 ta Pre-Intermediate Speaking — faqat qi rasmlari: data URL (≈1,6 MB) yana content-img manzillariga
--     (app_private.content_images'dagi 20 ta rasm v299 manzillariga to'liq mos, tekshirilgan). B ixtiyoriy:
--     B qatorlarini o'chirsangiz, rasmlar bank ichida (data URL) qoladi va bank ≈4,7 MB bo'lib qoladi.
-- Qolgan 301 ta darsda faqat _t farq qiladi — ular o'zgartirilmaydi.
-- Tiklangan darslarga _t = hozirgi server vaqti qo'yiladi: brauzerlar 15 soniyada yangi versiyani oladi.
--
-- Orqaga qaytarish: pastdagi "manual: v299 tiklashdan oldin" zaxirasidan:
--   update app_private.app_state_store set data=(select data from app_private.state_backups where key='newActionContentV1'
--     and note like 'manual: v299 tiklashdan oldin%' order by id desc limit 1), version=version+1, updated_at=now()
--   where key='newActionContentV1';

begin;

-- 0) Tekshiruv: bank hali v301, zaxira joyida
do $$ begin
 if (select version from app_private.app_state_store where key='newActionContentV1') <> 301 then
  raise exception 'Bank versiyasi 301 emas — keyin o‘zgargan. Skriptni qayta ko‘rib chiqing.'; end if;
 if not exists(select 1 from app_private.state_backups where id=106 and key='newActionContentV1' and version=299) then
  raise exception 'v299 zaxirasi (id 106) topilmadi.'; end if;
end $$;

-- 1) Zaxira: joriy holat va v299 (avto-zaxiralar 30 tadan keyin o'chadi, 'manual:' qoladi)
insert into app_private.state_backups(key,data,version,note)
 select key,data,version,'manual: v299 tiklashdan oldin (v'||version||'), 2026-12-19' from app_private.app_state_store where key='newActionContentV1';
insert into app_private.state_backups(key,data,version,note)
 select key,data,version,'manual: v299 nusxasi (id 106), 2026-12-19' from app_private.state_backups where id=106;

-- 2) Tiklash
with ks(part,k) as (values
  ('A','Pre-Intermediate|2|Writing 1'),('A','Pre-Intermediate|2|Writing 2'),('A','Pre-Intermediate|3|Writing 1'),('A','Pre-Intermediate|3|Writing 2'),
  ('A','Pre-Intermediate|4|Writing 1'),('A','Pre-Intermediate|4|Writing 2'),('A','Pre-Intermediate|5|Writing 1'),('A','Pre-Intermediate|5|Writing 2'),
  ('A','Pre-Intermediate|6|Writing 1'),('A','Pre-Intermediate|6|Writing 2'),('A','Pre-Intermediate|7|Writing 1'),('A','Pre-Intermediate|7|Writing 2'),
  ('A','Pre-Intermediate|8|Writing 1'),('A','Pre-Intermediate|8|Writing 2'),('A','Pre-Intermediate|9|Writing 1'),('A','Pre-Intermediate|9|Writing 2'),
  ('A','Pre-Intermediate|10|Writing 1'),('A','Pre-Intermediate|10|Writing 2'),('A','Pre-Intermediate|11|Writing 1'),('A','Pre-Intermediate|11|Writing 2'),
  ('A','Pre-Intermediate|12|Writing 1'),('A','Pre-Intermediate|12|Writing 2'),
  ('A','Pre-Intermediate|3|Listening 2'),('A','Pre-Intermediate|4|Listening 2'),('A','Pre-Intermediate|7|Listening 2'),
  ('A','Pre-Intermediate|9|Listening 1'),('A','Pre-Intermediate|9|Listening 2'),('A','Pre-Intermediate|10|Listening 1'),('A','Pre-Intermediate|10|Listening 2'),
  -- B (ixtiyoriy): faqat qi rasmlari
  ('B','Pre-Intermediate|2|Speaking 1'),('B','Pre-Intermediate|2|Speaking 2'),('B','Pre-Intermediate|3|Speaking 1'),('B','Pre-Intermediate|3|Speaking 2'),
  ('B','Pre-Intermediate|4|Speaking 1'),('B','Pre-Intermediate|4|Speaking 2'),('B','Pre-Intermediate|5|Speaking 1'),('B','Pre-Intermediate|6|Speaking 1'),
  ('B','Pre-Intermediate|6|Speaking 2'),('B','Pre-Intermediate|7|Speaking 1'),('B','Pre-Intermediate|8|Speaking 1'),('B','Pre-Intermediate|8|Speaking 2'),
  ('B','Pre-Intermediate|9|Speaking 1'),('B','Pre-Intermediate|10|Speaking 1'),('B','Pre-Intermediate|10|Speaking 2'),('B','Pre-Intermediate|11|Speaking 1'),
  ('B','Pre-Intermediate|12|Speaking 1'),('B','Pre-Intermediate|12|Speaking 2')),
 b as (select data->'items' it from app_private.state_backups where id=106),
 t as (select floor(extract(epoch from clock_timestamp())*1000)::bigint ms),
 o as (select jsonb_object_agg(ks.k, (b.it->ks.k) || jsonb_build_object('_t',t.ms)) v from ks, b, t where b.it ? ks.k)
update app_private.app_state_store s
   set data = jsonb_set(s.data,'{items}',(s.data->'items') || o.v), version = s.version+1, updated_at = now(), updated_by = null
  from o where s.key='newActionContentV1';

-- 3) Tekshiruv: A qismidagi 29 ta dars v299 bilan bir xil (_t dan tashqari), boshqa darslar o'chmagan
do $$ declare bad int; n int; begin
 select count(*) into bad from jsonb_each((select data->'items' from app_private.state_backups where id=106)) b(k,v)
  where (v - '_t') is distinct from (((select data->'items' from app_private.app_state_store where key='newActionContentV1')->k) - '_t')
    and (k like 'Pre-Intermediate|%|Writing %' or k like 'Pre-Intermediate|%|Listening %');
 select count(*) into n from jsonb_object_keys((select data->'items' from app_private.app_state_store where key='newActionContentV1'));
 if bad > 0 then raise exception 'Tiklash tekshiruvi: % ta Writing/Listening darsi v299 dan farq qiladi', bad; end if;
 if n < 348 then raise exception 'Tiklash tekshiruvi: darslar soni % (kutilgan ≥348)', n; end if;
 raise notice 'OK: % ta dars, Writing/Listening v299 bilan bir xil', n;
end $$;

commit;

-- Natija (ixtiyoriy):
-- select version, updated_at, octet_length(data::text) from app_private.app_state_store where key='newActionContentV1';
