#!/bin/bash
# public.rating_board / app_private.rating_rows testi: vaqtinchalik lokal Postgres, soxta ma'lumot (production'ga tegmaydi).
# Ishga tushirish: bash tests/db/rating_board_test.sh
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
SQL="$R/tools/sql/2026-12-rating-board.sql"; RB="$R/tools/sql/2026-12-rating-board.rollback.sql"
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-rbtest.XXXXXX); chmod 755 "$T"; [ "$(id -u)" = 0 ] && chown postgres "$T"
run() { if [ "$(id -u)" = 0 ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55441 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55441 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c client_min_messages=warning'
PSQL="psql -X -q -v ON_ERROR_STOP=1"; pass=0; fail=0
ok(){ echo "  OK   $1"; pass=$((pass+1)); }; bad(){ echo "  FAIL $1 ($2)"; fail=$((fail+1)); }
q(){ $PSQL -At -c "$1"; }
$PSQL <<'S'
create role authenticated; create role anon;
create schema app_private; create schema auth;
create table app_private.app_state_store(key text primary key, data jsonb, version int default 1);
create table public.profiles(id uuid primary key, role text, active boolean default true);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
create function app_private.student_pid() returns text language sql stable as $$ select nullif(current_setting('test.pid',true),'') $$;
insert into public.profiles values ('11111111-1111-1111-1111-111111111111','student',true),('22222222-2222-2222-2222-222222222222','teacher',true),('33333333-3333-3333-3333-333333333333','teacher',false);
insert into app_private.app_state_store(key,data) values
('newActionDirectorSharedV1','{"groups":[{"name":"E1","branch":"26","teacher":"Ali","direction":"Ingliz tili","status":"Faol"},{"name":"T1","branch":"21","teacher":"Hoca","direction":"Turk tili","status":"Faol"},{"name":"K1","branch":"26","teacher":"Miss K","direction":"Kids","status":"Faol"},{"name":"OLD","branch":"26","teacher":"X","status":"Arxiv"}],
 "people":[{"id":"p1","name":"Aziz","phone":"+998901112233","pin":"1234"},{"id":"p2","name":"Bek"},{"id":"p3","name":"Dilya"},{"id":"p4","name":"Eski"}],
 "enrollments":[{"personId":"p1","group":"E1","status":"Faol","marks":{"2026-12-02":"absent"}},{"personId":"p2","group":"T1","status":"Faol"},{"personId":"p3","group":"K1","status":"Muzlatilgan"},{"personId":"p4","group":"E1","status":"Arxiv"},{"personId":"p1","group":"OLD","status":"Faol"}]}'),
('newActionStudentAppV1','{"u":{"p1":{"attempts":[{"group":"E1","first":true,"month":"2026-12","score":8,"max":10},{"group":"E1","first":false,"month":"2026-12","score":10},{"group":"E1","first":true,"month":"2026-11","score":9},{"group":"E1","first":true,"month":"2026-12","score":3,"max":10,"workId":"w1"},{"group":"E1","first":true,"month":"2026-12","score":"x"}]}}}'),
('newActionStudentWorksV1','{"items":[{"id":"w1","score":"14"}]}'),
('newActionStudentOutcomesV1','{"finalExams":[{"studentId":"p1","score":20,"month":"2026-12"},{"studentId":"p1","score":5,"month":"2026-11"}]}'),
('newActionKidsV1','{"daily":{"p2":{"2026-12-01":35,"2026-12-03":30,"2026-11-29":20,"2026-12-05":""},"p3":{"2026-12-02":"12"}}}');
S
if $PSQL -f "$SQL" >/dev/null; then ok "migratsiya qo'llandi"; else bad "migratsiya" "xato"; fi
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p1' and grp='E1'")" = "38" ] && ok "ingliz: birinchi urinishlar 8 + ustoz bahosi max10 + final 20 = 38" || bad "ingliz ball" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p1'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p2'")" = "65" ] && ok "turk: dekabr kunlik 35+30 = 65 (noyabr va bo'sh qiymat kirmaydi)" || bad "turk" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p2'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p3'")" = "12" ] && ok "kids: muzlatilgan o'quvchi ham, 12" || bad "kids" "x"
[ "$(q "select count(*) from app_private.rating_rows('2026-12') where pid='p4' or grp='OLD'")" = "0" ] && ok "arxiv yozilish va arxiv guruh kirmaydi" || bad "arxiv" "x"
[ "$(q "select pts from app_private.rating_rows('2026-11') where pid='p1'")" = "14" ] && ok "noyabr: 9 + final 5 = 14" || bad "noyabr" "$(q "select pts from app_private.rating_rows('2026-11') where pid='p1'")"
# rating_board: kirgan o'quvchi
R1=$($PSQL -At -c "set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; set test.pid='p1'; select public.rating_board('2026-12')")
echo "$R1" | grep -q '"me": true' && ok "o'quvchi: o'z qatori me=true" || bad "me" "$R1"
echo "$R1" | grep -q 'phone\|pin\|p1' && bad "maxfiy maydonlar chiqmasligi" "$R1" || ok "telefon/PIN/personId qaytmaydi"
[ "$(echo "$R1" | python3 -c 'import json,sys;d=json.load(sys.stdin);print([x["pts"] for x in d])')" = "[65, 38, 12]" ] && ok "ball bo'yicha kamayish tartibi" || bad "tartib" "$R1"
R2=$($PSQL -At -c "set request.jwt.claim.sub='22222222-2222-2222-2222-222222222222'; select public.rating_board('2026-12')")
echo "$R2" | grep -q '"me": true' && bad "xodimda me" "$R2" || ok "o'qituvchi: me yo'q, ro'yxat bor"
$PSQL -At -c "set request.jwt.claim.sub='33333333-3333-3333-3333-333333333333'; select public.rating_board('2026-12')" >/dev/null 2>&1 && bad "nofaol profil" "ruxsat berildi" || ok "nofaol profil rad etiladi"
$PSQL -At -c "select public.rating_board('2026-12')" >/dev/null 2>&1 && bad "kirmagan" "ruxsat berildi" || ok "kirmagan foydalanuvchi rad etiladi"
$PSQL -At -c "set request.jwt.claim.sub='22222222-2222-2222-2222-222222222222'; select public.rating_board('x; drop')" >/dev/null 2>&1 && bad "oy tekshiruvi" "o'tdi" || ok "noto'g'ri oy rad etiladi"
[ "$(q "select has_function_privilege('anon','public.rating_board(text)','execute')")" = "f" ] && ok "anon chaqira olmaydi" || bad "anon" "t"
$PSQL -f "$RB" >/dev/null && [ "$(q "select count(*) from pg_proc where proname in ('rating_board','rating_rows')")" = "0" ] && ok "rollback ishlaydi" || bad "rollback" "x"
echo "NATIJA: $pass OK, $fail FAIL"; [ $fail = 0 ]
