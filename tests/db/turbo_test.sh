#!/bin/bash
# Multilevel Turbo (2026-12-21): rating_rows Turbo ballarini 2 ga bo'ladi, ustoz guruhga `level` yoza oladi.
# Vaqtinchalik lokal Postgres, soxta ma'lumot (production'ga tegmaydi). Ishga tushirish: bash tests/db/turbo_test.sh
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-tbtest.XXXXXX); chmod 755 "$T"; [ "$(id -u)" = 0 ] && chown postgres "$T"
run() { if [ "$(id -u)" = 0 ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55443 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55443 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c client_min_messages=warning'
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
insert into app_private.app_state_store(key,data) values
('newActionDirectorSharedV1','{"groups":[{"name":"E1","teacher":"Ali","direction":"Ingliz tili","course":"Elementary","status":"Faol"},
  {"name":"TB","teacher":"Ali","direction":"Ingliz tili","course":"Multilevel Turbo","level":"Elementary","status":"Faol"},
  {"name":"TB2","teacher":"Vali","course":" multilevel  turbo ","status":"Faol"},
  {"name":"ML","teacher":"Ali","direction":"Ingliz tili","course":"Multilevel","status":"Faol"},
  {"name":"K1","teacher":"Miss K","direction":"Kids","course":"Multilevel Turbo","status":"Faol"}],
 "people":[{"id":"p1","name":"Aziz"},{"id":"p5","name":"Turbo"},{"id":"p6","name":"Toq"},{"id":"p7","name":"Multi"},{"id":"p8","name":"Kid"}],
 "enrollments":[{"personId":"p1","group":"E1","status":"Faol"},{"personId":"p5","group":"TB","status":"Faol"},{"personId":"p6","group":"TB2","status":"Faol"},
  {"personId":"p7","group":"ML","status":"Faol"},{"personId":"p8","group":"K1","status":"Faol"}]}'),
('newActionStudentAppV1','{"u":{"p1":{"attempts":[{"group":"E1","first":true,"month":"2026-12","score":30}]},
 "p5":{"attempts":[{"group":"TB","first":true,"month":"2026-12","score":10},{"group":"TB","first":true,"month":"2026-12","score":10,"lv":1},{"group":"TB","first":true,"month":"2026-12","score":10,"lv":1},{"group":"TB","first":false,"month":"2026-12","score":9,"lv":1}]},
 "p6":{"attempts":[{"group":"TB2","first":true,"month":"2026-12","score":31}]},
 "p7":{"attempts":[{"group":"ML","first":true,"month":"2026-12","score":30}]}}}'),
('newActionStudentWorksV1','{"items":[]}'),
('newActionStudentOutcomesV1','{"finalExams":[{"studentId":"p5","score":20,"month":"2026-12"}]}'),
('newActionKidsV1','{"daily":{"p8":{"2026-12-01":35}}}');
S
# st_merge (umumiy massiv birlashtirish) — branch-scope migratsiyasidagi ta'rif
awk '/^create or replace function app_private.st_merge\(/{f=1} f{print} f&&/^end \$\$;/{exit}' "$R/tools/sql/2026-12-app-state-branch-scope.sql" > "$T/merge.sql"
$PSQL -f "$T/merge.sql" >/dev/null && ok "st_merge yuklandi" || bad "st_merge" "xato"
$PSQL -f "$R/tools/sql/2026-12-rating-board.sql" >/dev/null && $PSQL -f "$R/tools/sql/2026-12-turbo.rollback.sql" >/dev/null && ok "eski holat (rollback ta'riflari) yuklandi" || bad "eski holat" "xato"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p5'")" = "50" ] && ok "eski holat: Turbo bo'linmagan (10+10+10+20 = 50)" || bad "eski holat" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p5'")"
DB='{"groups":[{"name":"TB","teacher":"ali","course":"Multilevel Turbo","module":"3-modul","price":1},{"name":"X","teacher":"boshqa","course":"Beginner"}]}'
CL='{"groups":[{"name":"TB","teacher":"ali","course":"Multilevel Turbo","module":"3-modul","level":"Elementary","price":999},{"name":"X","teacher":"boshqa","course":"Beginner","level":"Intermediate"}]}'
[ "$(q "select app_private.st_ds_merge_teacher('$DB'::jsonb,'$CL'::jsonb,'ali',null)->'groups'->0->>'level'")" = "" ] && ok "eski holat: ustoz level yoza olmaydi" || bad "eski level" "yozildi"
$PSQL -f "$R/tools/sql/2026-12-turbo.sql" >/dev/null && ok "migratsiya qo'llandi" || bad "migratsiya" "xato"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p5'")" = "25.0" ] && ok "Turbo: (10 + 10 + 10 + final 20) / 2 = 25 (takroriy urinish kirmaydi)" || bad "Turbo" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p5'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p6'")" = "15.5" ] && ok "Turbo (kichik harf/bo'shliq, yo'nalishsiz): 31 / 2 = 15.5" || bad "TB2" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p6'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p1'")" = "30" ] && ok "oddiy Elementary: bo'linmaydi (30)" || bad "E1" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p1'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p7'")" = "30" ] && ok "Multilevel (Turbo emas): bo'linmaydi (30)" || bad "ML" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p7'")"
[ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p8'")" = "35" ] && ok "Kids (kurs nomida Turbo bo'lsa ham): kunlik ball bo'linmaydi (35)" || bad "K1" "$(q "select pts from app_private.rating_rows('2026-12') where pid='p8'")"
M=$(q "select app_private.st_ds_merge_teacher('$DB'::jsonb,'$CL'::jsonb,'ali',null)")
[ "$(echo "$M" | python3 -c 'import json,sys;print(json.load(sys.stdin)["groups"][0].get("level"))')" = "Elementary" ] && ok "ustoz o'z guruhiga level yozadi" || bad "level" "$M"
[ "$(echo "$M" | python3 -c 'import json,sys;print(json.load(sys.stdin)["groups"][0].get("price"))')" = "1" ] && ok "boshqa maydonlar (narx) o'zgarmaydi" || bad "narx" "$M"
[ "$(echo "$M" | python3 -c 'import json,sys;print(json.load(sys.stdin)["groups"][1].get("level"))')" = "None" ] && ok "boshqa ustoz guruhiga yozolmaydi" || bad "begona guruh" "$M"
R1=$($PSQL -At -c "insert into public.profiles values ('11111111-1111-1111-1111-111111111111','student',true); set request.jwt.claim.sub='11111111-1111-1111-1111-111111111111'; set test.pid='p5'; select public.rating_board('2026-12')")
echo "$R1" | python3 -c 'import json,sys;d=json.load(sys.stdin);r=[x for x in d if x["me"]][0];sys.exit(0 if r["pts"]==25 and r["group"]=="TB" else 1)' && ok "rating_board: o'quvchi o'z Turbo bali 25" || bad "rating_board" "$R1"
$PSQL -f "$R/tools/sql/2026-12-turbo.rollback.sql" >/dev/null && [ "$(q "select pts from app_private.rating_rows('2026-12') where pid='p5'")" = "50" ] && [ "$(q "select app_private.st_ds_merge_teacher('$DB'::jsonb,'$CL'::jsonb,'ali',null)->'groups'->0->>'level'")" = "" ] && ok "rollback ishlaydi" || bad "rollback" "x"
echo "NATIJA: $pass OK, $fail FAIL"; [ $fail = 0 ]
