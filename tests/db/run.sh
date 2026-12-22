#!/bin/bash
# daily_backups SQL testlari: vaqtinchalik lokal Postgres (soxta ma'lumot), production'ga tegmaydi.
#  1) tools/sql/2026-12-daily-backups-cleanup-once.sql — TRUNCATE+qaytarish tozalash (tekshiruvlar, rollback, lock timeout)
#  2) tools/sql/2026-12-daily-backups-retention.sql — take_daily_backup() 30 kun / qo'lda 3 kun, limit 20; rollback fayli
# Ishga tushirish: bash tests/db/run.sh   (postgresql 14+ binarlari kerak; root bo'lsa postgres foydalanuvchisi bilan ishlaydi)
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
SETUP="$R/tests/db/daily_backups_setup.sql"; CLEAN="$R/tools/sql/2026-12-daily-backups-cleanup-once.sql"
NEWFN="$R/tools/sql/2026-12-daily-backups-retention.sql"; OLDFN="$R/tools/sql/2026-12-daily-backups-retention.rollback.sql"
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-dbtest.XXXXXX); chmod 755 "$T"; AS=""; [ "$(id -u)" = 0 ] && { chown postgres "$T"; AS="su postgres -c"; }
run() { if [ -n "$AS" ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55439 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55439 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c timezone=UTC -c client_min_messages=warning'
PSQL="psql -X -q -v ON_ERROR_STOP=1"
pass=0; fail=0
ok()  { echo "  OK   $1"; pass=$((pass+1)); }
bad() { echo "  FAIL $1"; fail=$((fail+1)); }
q()   { $PSQL -At -c "$1"; }
setup() { $PSQL -f "$SETUP" >/dev/null; }

echo "=== Tozalash (cleanup-once) ==="
KEEP_FP_SQL="select md5(string_agg(id || '|' || taken_at || '|' || kind || '|' || coalesce(key,'~') || '|' || coalesce(md5(data::text),'~') || '|' || coalesce(version::text,'~'), ',' order by id)) from app_private.daily_backups"

echo "1) Asosiy holat"
setup
[ "$(q 'select count(*) from app_private.daily_backups')" = 579 ] && ok "boshida 579 qator" || bad "boshlang'ich soni"
fp_expected=$(q "$KEEP_FP_SQL where (key = 'newActionContentV1' and kind <> 'app_state' and taken_at < '2026-12-18') is not true")
seq_before=$(q "select last_value from app_private.daily_backups_id_seq")
size_before=$(q "select pg_total_relation_size('app_private.daily_backups')")
if $PSQL -f "$CLEAN" >$T/out1.txt 2>&1; then ok "skript xatosiz tugadi"; else bad "skript xato: $(cat $T/out1.txt)"; fi
[ "$(q 'select count(*) from app_private.daily_backups')" = 497 ] && ok "497 qator qoldi" || bad "qolgan soni $(q 'select count(*) from app_private.daily_backups')"
[ "$(q "select count(*) from app_private.daily_backups where key='newActionContentV1' and kind <> 'app_state' and taken_at < '2026-12-18'")" = 0 ] && ok "o'chiriladiganlar qolmadi" || bad "o'chiriladiganlar qoldi"
[ "$(q "$KEEP_FP_SQL")" = "$fp_expected" ] && ok "qolgan qatorlar bayt-ba-bayt bir xil (fingerprint)" || bad "fingerprint farq qiladi"
[ "$(q "select count(*) from app_private.daily_backups where key is null")" = 131 ] && ok "NULL key'li 131 qator joyida" || bad "NULL key qatorlar"
[ "$(q "select count(*) from app_private.daily_backups where kind='pre-edge' or kind='pre-fix-balance' or kind='pre-module-backfill' or (kind='app_state' and version=250)")" = 4 ] && ok "chegaradagi 4 qator joyida" || bad "chegaradagi qatorlar"
[ "$(q "select last_value from app_private.daily_backups_id_seq")" = "$seq_before" ] && ok "id ketma-ketligi o'zgarmadi ($seq_before)" || bad "sequence o'zgardi"
new_id=$(q "insert into app_private.daily_backups(kind,key,data) values ('t','t','{}') returning id")
[ "$new_id" -gt "$seq_before" ] && ok "yangi qator keyingi id oldi ($new_id)" || bad "yangi id $new_id"
size_after=$(q "select pg_total_relation_size('app_private.daily_backups')")
echo "     hajm: $(q "select pg_size_pretty($size_before::bigint)") -> $(q "select pg_size_pretty($size_after::bigint)")"
[ "$size_after" -lt $((size_before / 3)) ] && ok "jadval siqildi" || bad "jadval siqilmadi"

echo "2) Xato shart (NOT (...)) NULL key qatorlarni yo'qotishi tekshiruvda ushlanadi"
setup
sed 's/) is not true;/);/; s/where (key = .newActionContentV1. and kind <> .app_state. and taken_at < .2026-12-18.);/where not (key = '"'"'newActionContentV1'"'"' and kind <> '"'"'app_state'"'"' and taken_at < '"'"'2026-12-18'"'"');/' "$CLEAN" > $T/buggy.sql
grep -q "where not (key" $T/buggy.sql || bad "buggy variant yasalmadi"
out=$($PSQL -f $T/buggy.sql 2>&1)
echo "$out" | grep -q "tekshiruv-1 xato" && ok "xato ushlandi: $(echo "$out" | grep -o 'tekshiruv-1[^\n]*' | head -1)" || bad "xato ushlanmadi: $out"
[ "$(q 'select count(*) from app_private.daily_backups')" = 579 ] && ok "rollback: 579 qator joyida" || bad "rollback bo'lmadi"

echo "3) O'chiriladiganlar soni 82 emas (83) -> to'xtaydi"
setup
q "insert into app_private.daily_backups(taken_at,kind,key,data) values ('2026-12-17 10:00+00','pre-x','newActionContentV1','{}')" >/dev/null
out=$($PSQL -f "$CLEAN" 2>&1)
echo "$out" | grep -q "tekshiruv-1 xato" && ok "to'xtadi" || bad "to'xtamadi: $out"
[ "$(q 'select count(*) from app_private.daily_backups')" = 580 ] && ok "rollback: 580 qator joyida" || bad "rollback bo'lmadi"

echo "4) Jadvalni boshqa seans band qilgan -> 15 s dan keyin xavfsiz voz kechadi"
setup
$PSQL -c "begin; lock table app_private.daily_backups in row exclusive mode; select pg_sleep(25); commit;" >/dev/null 2>&1 &
sleep 1
t0=$(date +%s)
out=$($PSQL -f "$CLEAN" 2>&1)
t1=$(date +%s)
echo "$out" | grep -q "lock timeout" && ok "lock timeout ($((t1-t0)) s)" || bad "kutilgan lock timeout emas: $out"
wait
[ "$(q 'select count(*) from app_private.daily_backups')" = 579 ] && ok "579 qator joyida" || bad "o'zgarib ketdi"


echo "=== take_daily_backup() ==="


$PSQL >/dev/null <<'SQL'
drop schema if exists app_private cascade;
create schema app_private;
create table app_private.daily_backups (id bigserial primary key, taken_at timestamptz not null default now(),
  kind text not null, key text, data jsonb, version bigint);
create table app_private.app_state_store (key text primary key, data jsonb, version bigint);
insert into app_private.app_state_store values ('newActionContentV1','{"l":1}',302), ('newActionKidsV1','{"k":1}',5);
do $$ declare t text; begin
 foreach t in array array['profiles','students','enrollments','payments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays'] loop
  execute format('drop table if exists public.%I; create table public.%I (id int, v text); insert into public.%I values (1, %L)', t, t, t, t);
 end loop; end $$;
-- eski ma'lumot
insert into app_private.daily_backups (taken_at, kind, key, data) values
 (now() - interval '31 days', 'app_state', 'newActionContentV1', '{}'),   -- A: 30 kundan eski kechki -> o'chadi
 (now() - interval '29 days', 'app_state', 'newActionContentV1', '{}'),   -- B: 29 kunlik kechki -> qoladi
 (now() - interval '29 days', 'payments', null, '[]'),                    -- C: 29 kunlik jadval nusxasi -> qoladi
 (now() - interval '2 days',  'pre-l9-fmt', 'newActionContentV1', '{}'),  -- D: 2 kunlik qo'lda -> qoladi
 (now() - interval '4 days',  'pre-module-backfill', null, '{}');        -- E: 4 kunlik qo'lda, key NULL -> o'chadi
-- 25 ta 4 kunlik qo'lda nusxa (limit 20 tekshiruvi)
insert into app_private.daily_backups (taken_at, kind, key, data)
select now() - interval '4 days' - (g || ' minutes')::interval, 'pre-x' || g, 'newActionContentV1', '{}' from generate_series(1, 25) g;
SQL
$PSQL -f "$NEWFN" >/dev/null && ok "funksiya yaratildi" || bad "funksiya yaratilmadi"

q "select app_private.take_daily_backup()" >/dev/null && ok "1-kecha ishladi" || bad "1-kecha xato"
[ "$(q "select count(*) from app_private.daily_backups where kind='app_state' and taken_at > now() - interval '1 minute'")" = 2 ] && ok "2 ta app_state nusxa qo'shildi" || bad "app_state nusxa"
[ "$(q "select count(*) from app_private.daily_backups where key is null and taken_at > now() - interval '1 minute'")" = 13 ] && ok "13 ta jadval nusxasi qo'shildi" || bad "jadval nusxalari"
[ "$(q "select count(*) from app_private.daily_backups where taken_at < now() - interval '30 days'")" = 0 ] && ok "A (31 kunlik) o'chdi" || bad "A qoldi"
[ "$(q "select count(*) from app_private.daily_backups where taken_at between now() - interval '29 days 1 minute' and now() - interval '28 days'")" = 2 ] && ok "B va C (29 kunlik kechki/jadval) qoldi" || bad "B/C"
[ "$(q "select count(*) from app_private.daily_backups where kind='pre-l9-fmt'")" = 1 ] && ok "D (2 kunlik qo'lda) qoldi" || bad "D o'chdi"
old_manual=$(q "select count(*) from app_private.daily_backups where kind not in ('app_state') and key is distinct from null and kind like 'pre-%' and taken_at < now() - interval '3 days'")
old_e=$(q "select count(*) from app_private.daily_backups where kind='pre-module-backfill'")
# 26 ta eski qo'lda (E + 25) dan 20 tasi (eng kichik id) o'chishi kerak: E (id 5) + pre-x1..19 -> 6 ta qoladi
left=$(q "select count(*) from app_private.daily_backups where kind <> 'app_state' and kind not in ('payments','profiles','students','enrollments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays') and taken_at < now() - interval '3 days'")
[ "$left" = 6 ] && ok "1-kecha: limit 20 — 26 tadan 6 ta eski qo'lda qoldi" || bad "1-kecha qolgan eski qo'lda: $left"
[ "$old_e" = 0 ] && ok "E (key NULL, eng eski) birinchi o'chdi" || bad "E qoldi"

q "select app_private.take_daily_backup()" >/dev/null && ok "2-kecha ishladi" || bad "2-kecha xato"
left=$(q "select count(*) from app_private.daily_backups where kind <> 'app_state' and kind not in ('payments','profiles','students','enrollments','attendance','manual_grades','daily_points','leads','expenses','study_groups','branches','rooms','holidays') and taken_at < now() - interval '3 days'")
[ "$left" = 0 ] && ok "2-kecha: qolgan 6 tasi ham o'chdi" || bad "2-kecha qolgan: $left"
[ "$(q "select count(*) from app_private.daily_backups where kind='pre-l9-fmt'")" = 1 ] && ok "D hali joyida" || bad "D o'chdi"
[ "$(q "select count(*) from app_private.daily_backups where kind='payments'")" = 3 ] && ok "jadval nusxalari (payments 1 eski + 2 yangi) joyida" || bad "payments: $(q "select count(*) from app_private.daily_backups where kind='payments'")"

# rollback fayli ham sintaktik to'g'ri (asl funksiya qaytadi)
$PSQL -f "$OLDFN" >/dev/null && ok "rollback fayli qo'llandi" || bad "rollback fayli xato"
[ "$(q "select position('limit 20' in prosrc) from pg_proc where proname='take_daily_backup'")" = 0 ] && ok "rollback'dan keyin asl versiya" || bad "rollback ishlamadi"

echo "Natija: $pass OK, $fail FAIL"
[ $fail -eq 0 ]
