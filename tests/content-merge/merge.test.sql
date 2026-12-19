-- newActionContentV1 element-darajali birlashtirish testlari (faqat mahalliy test bazasi, soxta ma'lumot).
-- 2026-12-19 hodisasi: direktor brauzerida bank bo'sh edi, standart darslardan (seed) qurilgan bank
-- yangi _t bilan yuborildi (v301) va serverdagi yangiroq/boyroq darslar eski holatga qaytdi.
\set ON_ERROR_STOP 1
set client_min_messages = notice;
create temp table t_res(name text, ok boolean);
create function pg_temp.chk(n text, c boolean) returns void language plpgsql as $$
begin insert into t_res values(n, coalesce(c,false)); raise notice '% %', case when coalesce(c,false) then 'PASS' else 'FAIL' end, n; end $$;

-- T_SRV: serverdagi _t (2026-12-18 15:38), T_NOW: mijoz yangi qo'ygan _t (2026-12-19 07:29)
create function pg_temp.srv() returns jsonb language sql as $$ select jsonb_build_object('items', jsonb_build_object(
  'P|8|Speaking 1', jsonb_build_object('by','Direktor','qs',jsonb_build_array('q1','q2','q3','q4 Look at the pictures'),
      'qi',jsonb_build_object('3','https://example.invalid/content-img?id=aaa'),'updatedAt','2026-12-12 17:05','_t',1797608290584),
  'P|2|Writing 1', jsonb_build_object('by','Direktor','topic','EDITED topic (12-18)','updatedAt','2026-12-18 14:32','_t',1797608290584),
  'P|4|Writing 2', jsonb_build_object('by','Direktor','topic','EDITED story (12-18)','img','https://example.invalid/content-img?id=bbb','updatedAt','2026-12-18 14:32','_t',1797608290584),
  'P|10|Listening 1', jsonb_build_object('by','Direktor','qs',(select jsonb_agg(jsonb_build_object('q','Q'||i,'a',0)) from generate_series(1,16) i),'updatedAt','2026-12-12 11:00','_t',1797608290584),
  'P|1|Only server', jsonb_build_object('title','server only','updatedAt','2026-12-14 10:00','_t',1797608290584)),
 'seeded', jsonb_build_object('P|8|Speaking 1',1), 'deleted', '{}'::jsonb, 'mig', jsonb_build_object('v31',1)) $$;

-- faqat standart darslardan qurilgan bank (mijozda bank yo'q edi): _b yo'q, hamma darsda yangi _t
create function pg_temp.seeds_only() returns jsonb language sql as $$ select jsonb_build_object('items', jsonb_build_object(
  'P|8|Speaking 1', jsonb_build_object('by','Direktor','qs',jsonb_build_array('q1','q2','q3','q4 Look at the pictures'),
      'qi',jsonb_build_object('3','data:image/jpeg;base64,AAAA'),'updatedAt','2026-12-12 17:05','_t',1797665399766),
  'P|2|Writing 1', jsonb_build_object('by','Direktor','topic','OLD seed topic','updatedAt','2026-12-12 14:50','_t',1797665399767),
  'P|4|Writing 2', jsonb_build_object('by','Direktor','topic','OLD seed story','img','data:image/jpeg;base64,BBBB','updatedAt','2026-12-12 16:00','_t',1797665399768),
  'P|10|Listening 1', jsonb_build_object('by','Direktor','qs',(select jsonb_agg(jsonb_build_object('q','Q'||i,'a',0)) from generate_series(1,10) i),'updatedAt','2026-12-12 11:00','_t',1797665399769)),
 'seeded', jsonb_build_object('P|8|Speaking 1',1,'P|2|Writing 1',1,'P|4|Writing 2',1,'P|10|Listening 1',1)) $$;

create function pg_temp.reset(d jsonb) returns void language sql as $$
 delete from app_private.app_state_store where key='newActionContentV1';
 delete from app_private.state_backups where key='newActionContentV1';
 insert into app_private.app_state_store(key,data,version) values('newActionContentV1', d, 10) $$;
create function pg_temp.cur() returns jsonb language sql as $$ select data from app_private.app_state_store where key='newActionContentV1' $$;
create function pg_temp.ver() returns bigint language sql as $$ select version from app_private.app_state_store where key='newActionContentV1' $$;
create function pg_temp.it(k text) returns jsonb language sql as $$ select pg_temp.cur()->'items'->k $$;
-- serverdagi nusxa (_t'siz) bilan solishtirish
create function pg_temp.same(k text) returns boolean language sql as $$ select (pg_temp.it(k) - '_t') = ((pg_temp.srv()->'items'->k) - '_t') $$;
-- mijoz bankini server bankidan olib, bitta darsni o'zgartirish
create function pg_temp.edit(k text, patch jsonb) returns jsonb language sql as $$
 select jsonb_set(pg_temp.srv(), array['items',k], (pg_temp.srv()->'items'->k) || patch) $$;
create function pg_temp.put(d jsonb) returns bigint language sql as $$ select public.state_put('newActionContentV1', d, pg_temp.ver()) $$;

-- 1. Hodisa: seeds-only bank serverdagi darslarni bosmasligi kerak
select pg_temp.reset(pg_temp.srv()); select pg_temp.put(pg_temp.seeds_only());
select pg_temp.chk('1a seeds-only: yangi Writing mavzusi (updatedAt yangiroq) saqlanadi', pg_temp.same('P|2|Writing 1'));
select pg_temp.chk('1b seeds-only: Writing rasmi va mavzusi saqlanadi', pg_temp.same('P|4|Writing 2'));
select pg_temp.chk('1c seeds-only: 16 savolli Listening 10 savolga tushmaydi (updatedAt bir xil)', pg_temp.same('P|10|Listening 1'));
select pg_temp.chk('1d seeds-only: Speaking qi serverdagicha qoladi', pg_temp.same('P|8|Speaking 1'));
select pg_temp.chk('1e seeds-only: faqat serverda bor dars saqlanadi', pg_temp.same('P|1|Only server'));
select pg_temp.chk('1f seeds-only: mig saqlanadi', pg_temp.cur()->'mig' = '{"v31":1}');

-- 2. Eski mijoz (_b yo'q): yangi tahrir (updatedAt yangiroq, _t yangiroq) qabul qilinadi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"topic":"Director edit","updatedAt":"2026-12-19T08:00","_t":1797667200000}'));
select pg_temp.chk('2 eski mijoz: yangi updatedAt bilan tahrir qabul qilinadi', pg_temp.it('P|2|Writing 1')->>'topic' = 'Director edit');

-- 3. Eski mijoz (_b yo'q): updatedAt bir xil, mazmun boshqa — serverdagisi qoladi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|10|Listening 1', jsonb_build_object('qs',(select jsonb_agg(jsonb_build_object('q','Q'||i,'a',0)) from generate_series(1,5) i),'_t',1797667200000)));
select pg_temp.chk('3 eski mijoz: updatedAt bir xil bo''lsa server nusxasi qoladi', pg_temp.same('P|10|Listening 1'));

-- 4. Yangi mijoz: _b = serverdagi _t, bir daqiqa ichida ikkinchi saqlash (updatedAt bir xil) — qabul qilinadi, _b saqlanmaydi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|10|Listening 1', jsonb_build_object('qs',(select jsonb_agg(jsonb_build_object('q','N'||i,'a',1)) from generate_series(1,17) i),'_t',1797608290590,'_b',1797608290584)));
select pg_temp.chk('4a yangi mijoz: _b mos — tahrir qabul qilinadi', jsonb_array_length(pg_temp.it('P|10|Listening 1')->'qs') = 17);
select pg_temp.chk('4b _b serverda saqlanmaydi', not (pg_temp.it('P|10|Listening 1') ? '_b'));

-- 5. Yangi mijoz, eskirgan nusxa: _b < serverdagi _t — rad etiladi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"topic":"stale edit","updatedAt":"2026-12-19T08:00","_t":1797667200000,"_b":1797600000000}'));
select pg_temp.chk('5 eskirgan nusxadan tahrir (_b eski) serverdagini bosmaydi', pg_temp.same('P|2|Writing 1'));

-- 6-8. Rasmlar: qabul qilingan tahrirda qi/img bo'lmasa serverdagisi saqlanadi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(jsonb_set(pg_temp.srv(), '{items,P|8|Speaking 1}', ((pg_temp.srv()->'items'->'P|8|Speaking 1') - 'qi') || '{"title":"new title","updatedAt":"2026-12-19T08:00","_t":1797667200000,"_b":1797608290584}'));
select pg_temp.chk('6a qi yo''q tahrir: title yangilandi', pg_temp.it('P|8|Speaking 1')->>'title' = 'new title');
select pg_temp.chk('6b qi yo''q tahrir: serverdagi qi saqlandi', pg_temp.it('P|8|Speaking 1')->'qi' = '{"3":"https://example.invalid/content-img?id=aaa"}');
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|4|Writing 2', '{"img":"","topic":"new story","updatedAt":"2026-12-19T08:00","_t":1797667200000}'));
select pg_temp.chk('7a bo''sh img bilan tahrir: mavzu yangilandi', pg_temp.it('P|4|Writing 2')->>'topic' = 'new story');
select pg_temp.chk('7b bo''sh img bilan tahrir: serverdagi img saqlandi', pg_temp.it('P|4|Writing 2')->>'img' = 'https://example.invalid/content-img?id=bbb');
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|8|Speaking 1', '{"qi":{"5":"data:image/jpeg;base64,CCCC","3":""},"updatedAt":"2026-12-19T08:00","_t":1797667200000,"_b":1797608290584}'));
select pg_temp.chk('8 qi: yangi rasm qo''shiladi, bo''sh qiymat serverdagini o''chirmaydi',
  pg_temp.it('P|8|Speaking 1')->'qi' = '{"3":"https://example.invalid/content-img?id=aaa","5":"data:image/jpeg;base64,CCCC"}');

-- 9. Serverda yo'q yangi dars (_b yo'q) qo'shiladi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(jsonb_set(pg_temp.srv(), '{items,P|3|Reading 1}', '{"pass":"new","updatedAt":"2026-12-12 15:00","_t":1797667200000}'));
select pg_temp.chk('9 yangi dars qo''shiladi', pg_temp.it('P|3|Reading 1')->>'pass' = 'new');

-- 10. O'chirish (deleted) ishlaydi, keyin qayta yaratish ham ishlaydi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put((pg_temp.srv() #- '{items,P|2|Writing 1}') || '{"deleted":{"P|2|Writing 1":1797667200000}}');
select pg_temp.chk('10a deleted orqali o''chirish ishlaydi', pg_temp.it('P|2|Writing 1') is null);
select pg_temp.put(jsonb_set(pg_temp.cur(), '{items,P|2|Writing 1}', '{"topic":"recreated","updatedAt":"2026-12-19T09:00","_t":1797667300000}'));
select pg_temp.chk('10b o''chirilgandan keyin qayta yaratish ishlaydi', pg_temp.it('P|2|Writing 1')->>'topic' = 'recreated');

-- 11. Farq faqat _b da bo'lsa — versiya oshmaydi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"_b":1797608290584}'));
select pg_temp.chk('11 faqat _b farq qilsa versiya oshmaydi', pg_temp.ver() = 10);

-- 12. Eski mijoz, _t eski (updatedAt yangi bo'lsa ham) — avvalgidek server nusxasi qoladi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"topic":"old _t","updatedAt":"2026-12-19T08:00","_t":1797600000000}'));
select pg_temp.chk('12 eski _t serverdagini bosmaydi', pg_temp.same('P|2|Writing 1'));

-- 13. Yangi mijoz soati oldinda (_b > serverdagi _t) — qabul qilinadi
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"topic":"clock ahead","updatedAt":"2026-12-19T08:00","_t":1797608400000,"_b":1797608300000}'));
select pg_temp.chk('13 _b >= serverdagi _t — qabul qilinadi', pg_temp.it('P|2|Writing 1')->>'topic' = 'clock ahead');

-- 14. Kelajakdagi _t (soat juda oldinda) — trigger hozirgi vaqtga tushiradi (avvalgi xatti-harakat)
select pg_temp.reset(pg_temp.srv());
select pg_temp.put(pg_temp.edit('P|2|Writing 1', '{"topic":"future","updatedAt":"2026-12-31T08:00","_t":4102444800000}'));
select pg_temp.chk('14 kelajakdagi _t hozirgi vaqtga tushiriladi',
  pg_temp.it('P|2|Writing 1')->>'topic' = 'future' and (pg_temp.it('P|2|Writing 1')->>'_t')::numeric < 4102444800000);

do $$ declare f int; t int; begin select count(*) filter (where not ok), count(*) into f, t from t_res;
 raise notice '=== % ta testdan % tasi o''tdi ===', t, t - f; if f > 0 then raise exception '% ta test yiqildi', f; end if; end $$;
