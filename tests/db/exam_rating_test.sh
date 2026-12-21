#!/bin/bash
# Imtihonlar (2026-12-21): 100 ballik imtihon natijasi (finalExams) reytingga kirmaydi; imtihon kunining 0–35 reyting bali
# (newActionStudentOutcomesV1.examRating) shu oy reytingiga qo'shiladi — o'z guruhi bo'yicha, Turbo'da 2 ga bo'linadi.
# Vaqtinchalik lokal Postgres, soxta ma'lumot (production'ga tegmaydi). Ishga tushirish: bash tests/db/exam_rating_test.sh
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-extest.XXXXXX); chmod 755 "$T"; [ "$(id -u)" = 0 ] && chown postgres "$T"
run() { if [ "$(id -u)" = 0 ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55447 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55447 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c client_min_messages=warning'
PSQL="psql -X -q -v ON_ERROR_STOP=1"; pass=0; fail=0
ok(){ echo "  OK   $1"; pass=$((pass+1)); }; bad(){ echo "  FAIL $1 ($2)"; fail=$((fail+1)); }
q(){ $PSQL -At -c "$1"; }
pts(){ q "select pts from app_private.rating_rows('2026-12') where pid='$1' and grp='$2'"; }
$PSQL <<'S'
create role authenticated; create role anon;
create schema app_private; create schema auth;
create table app_private.app_state_store(key text primary key, data jsonb, version int default 1);
create table public.profiles(id uuid primary key, role text, active boolean default true);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
create function app_private.student_pid() returns text language sql stable as $$ select nullif(current_setting('test.pid',true),'') $$;
insert into app_private.app_state_store(key,data) values
('newActionDirectorSharedV1','{"groups":[{"name":"E1","teacher":"Ali","direction":"Ingliz tili","course":"Elementary","status":"Faol"},
  {"name":"E2","teacher":"Vali","direction":"Ingliz tili","course":"Beginner","status":"Faol"},
  {"name":"TB","teacher":"Ali","direction":"Ingliz tili","course":"Multilevel Turbo","level":"Elementary","status":"Faol"},
  {"name":"K1","teacher":"Miss K","direction":"Kids","course":"Go Getter 1","status":"Faol"}],
 "people":[{"id":"p1","name":"Aziz"},{"id":"p2","name":"Bek"},{"id":"p5","name":"Turbo"},{"id":"p8","name":"Kid"}],
 "enrollments":[{"personId":"p1","group":"E1","status":"Faol"},{"personId":"p1","group":"E2","status":"Faol"},{"personId":"p2","group":"E1","status":"Faol"},
  {"personId":"p5","group":"TB","status":"Faol"},{"personId":"p8","group":"K1","status":"Faol"}]}'),
('newActionStudentAppV1','{"u":{"p1":{"attempts":[{"group":"E1","first":true,"month":"2026-12","score":10}]},
 "p2":{"attempts":[{"group":"E1","first":true,"month":"2026-12","score":10}]},
 "p5":{"attempts":[{"group":"TB","first":true,"month":"2026-12","score":10,"lv":1}]}}}'),
('newActionStudentWorksV1','{"items":[]}'),
('newActionStudentOutcomesV1','{"finalExams":[{"examId":"x1","studentId":"p1","group":"E1","score":75,"max":100,"date":"2026-12-10","month":"2026-12"}],
 "examRating":[{"examId":"x1","studentId":"p1","group":"E1","date":"2026-12-10","pts":30},
               {"examId":"x0","studentId":"p1","group":"E1","date":"2026-11-28","pts":20},
               {"examId":"x2","studentId":"p2","group":"E1","date":"2026-12-10","pts":99},
               {"examId":"x3","studentId":"p5","group":"TB","date":"2026-12-10","pts":30},
               {"examId":"x4","studentId":"p8","group":"K1","date":"2026-12-10","pts":30},
               {"examId":"x5","studentId":"p2","group":"E1","date":"2026-12-11","pts":"abc"}]}'),
('newActionKidsV1','{"daily":{"p8":{"2026-12-01":35}}}');
S
awk '/^create or replace function app_private.st_merge\(/{f=1} f{print} f&&/^end \$\$;/{exit}' "$R/tools/sql/2026-12-app-state-branch-scope.sql" > "$T/merge.sql"
$PSQL -f "$T/merge.sql" >/dev/null && $PSQL -f "$R/tools/sql/2026-12-rating-board.sql" >/dev/null && $PSQL -f "$R/tools/sql/2026-12-turbo.sql" >/dev/null && ok "joriy holat (turbo) yuklandi" || bad "joriy holat" "xato"
[ "$(pts p1 E1)" = "85" ] && ok "eski holat: 100 ballik 75 reytingga kirardi (10 + 75)" || bad "eski holat" "$(pts p1 E1)"
$PSQL -f "$R/tools/sql/2026-12-exam-rating.sql" >/dev/null && ok "migratsiya qo'llandi" || bad "migratsiya" "xato"
[ "$(pts p1 E1)" = "40" ] && ok "urinish 10 + imtihon kuni 30 = 40 (100 ballik 75 kirmaydi, o'tgan oy 20 kirmaydi)" || bad "E1 p1" "$(pts p1 E1)"
[ "$(pts p1 E2)" = "0" ] && ok "boshqa guruhda (E2) shu imtihon bali qo'shilmaydi" || bad "E2 p1" "$(pts p1 E2)"
[ "$(pts p2 E1)" = "45" ] && ok "35 dan katta ball 35 deb olinadi, raqam bo'lmagani tashlanadi (10 + 35)" || bad "p2" "$(pts p2 E1)"
[ "$(pts p5 TB)" = "20.0" ] && ok "Turbo: (10 + 30) / 2 = 20" || bad "Turbo" "$(pts p5 TB)"
[ "$(pts p8 K1)" = "35" ] && ok "Kids: faqat kunlik ball (imtihon bali qo'shilmaydi)" || bad "Kids" "$(pts p8 K1)"
[ "$(q "select pts from app_private.rating_rows('2026-11') where pid='p1' and grp='E1'")" = "20" ] && ok "o'tgan oy imtihon bali o'z oyida (20)" || bad "noyabr" "$(q "select pts from app_private.rating_rows('2026-11') where pid='p1' and grp='E1'")"
[ "$(q "select has_function_privilege('authenticated','app_private.rating_rows(text)','execute')")" = "f" ] && ok "rating_rows faqat ichki (authenticated chaqira olmaydi)" || bad "huquq" "x"
R1=$($PSQL -At -c "insert into public.profiles values ('11111111-1111-1111-1111-111111111111','student',true); set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; set test.pid='p1'; select public.rating_board('2026-12')")
echo "$R1" | python3 -c 'import json,sys;d=json.load(sys.stdin);r=[x for x in d if x["me"] and x["group"]=="E1"][0];sys.exit(0 if r["pts"]==40 else 1)' && ok "rating_board: o'quvchi E1 bali 40" || bad "rating_board" "$R1"
$PSQL -f "$R/tools/sql/2026-12-exam-rating.rollback.sql" >/dev/null && [ "$(pts p1 E1)" = "85" ] && ok "rollback: avvalgi holat (85)" || bad "rollback" "$(pts p1 E1)"
echo "NATIJA: $pass OK, $fail FAIL"; [ $fail = 0 ]
