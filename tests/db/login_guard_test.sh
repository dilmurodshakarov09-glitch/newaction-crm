#!/bin/bash
# Kirish urinishlari cheklovi (2026-12-22): vaqtinchalik lokal Postgres, soxta hisoblar. Ishga tushirish: bash tests/db/login_guard_test.sh
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-lgtest.XXXXXX); chmod 755 "$T"; [ "$(id -u)" = 0 ] && chown postgres "$T"
run() { if [ "$(id -u)" = 0 ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55449 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55449 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c client_min_messages=warning'
PSQL="psql -X -q -v ON_ERROR_STOP=1"; pass=0; fail=0
eq(){ if [ "$2" = "$3" ]; then echo "  OK   $1"; pass=$((pass+1)); else echo "  FAIL $1 (keldi: $2, kerak: $3)"; fail=$((fail+1)); fi; }
q(){ $PSQL -At -c "$1" 2>&1; }
$PSQL <<'S'
create role authenticated; create role anon; create role service_role;
create schema app_private; create schema auth; create schema extensions; create extension pgcrypto schema extensions;
grant usage on schema public to anon, authenticated;
create table auth.users(id uuid primary key, email text unique, encrypted_password text, updated_at timestamptz);
create function public.set_short_password(uid uuid, pw text) returns void language sql security definer as $$ update auth.users set encrypted_password=extensions.crypt(pw, extensions.gen_salt('bf',4)) where id=uid $$;
insert into auth.users(id,email,encrypted_password) select ('00000000-0000-0000-0000-00000000000'||n)::uuid, '99890111111'||n||'@accounts.newaction.invalid', extensions.crypt('123'||n, extensions.gen_salt('bf',4)) from generate_series(1,9) n;
S
SQL="$R/tools/sql/2026-12-login-guard.sql"
$PSQL -f "$SQL" >/dev/null || { echo "migratsiya xato"; exit 1; }
$PSQL -f "$SQL" >/dev/null; eq "migratsiyani qayta ishlatish zararsiz" "$?" 0
# lg <telefon> <parol> <ip> — sahifadagidek anon roli bilan
lg(){ $PSQL -At -c "set role anon; set request.headers='{\"cf-connecting-ip\":\"$3\"}'; select public.login_start('$1','$2')" 2>&1; }
f(){ python3 -c "import json,sys;d=json.loads(sys.argv[1]);print(d.get(sys.argv[2]))" "$1" "$2"; }
# auth xizmati (GoTrue) shu parolni qabul qiladimi
direct(){ q "select encrypted_password=extensions.crypt('$2',encrypted_password) from auth.users where email='998$1@accounts.newaction.invalid'"; }
ago(){ q "update app_private.login_attempts set at=at-interval '$2' where phone='$1'" >/dev/null; }

echo "— 1-bosqich (sanash, to'g'ridan-to'g'ri yo'l hali ochiq)"
r=$(lg "+998 90 111-11-11" 1231 1.1.1.1); eq "to'g'ri parol o'tadi" "$(f "$r" ok)" True; eq "parol almashmagan (kalit yo'q)" "$(f "$r" key)" None
eq "eski sahifa ham kiradi" "$(direct 901111111 1231)" t
r=$(lg 901111112 0000 1.1.1.1); eq "xato parol rad" "$(f "$r" ok)" False; eq "qulf emas" "$(f "$r" locked)" None
r=$(lg 909999999 0000 1.1.1.1); eq "hisobi yo'q telefon — xuddi shu javob" "$(f "$r" error)" "$(f "$(lg 901111112 0001 1.1.1.1)" error)"
eq "hisobi yo'q telefon sanalmaydi" "$(q "select count(*) from app_private.login_attempts where phone='909999999'")" 0
r=$(lg 90111 1231 1.1.1.1); eq "chala telefon — xato emas, rad" "$(f "$r" ok)" False
r=$(lg 901111113 "" 1.1.1.1); eq "bo'sh parol rad" "$(f "$r" ok)" False
for i in 1 2 3 4; do lg 901111114 000$i 2.2.2.2 >/dev/null; done
r=$(lg 901111114 1234 2.2.2.2); eq "4 xatodan keyin to'g'risi o'tadi" "$(f "$r" ok)" True
for i in 1 2 3 4; do lg 901111114 000$i 3.3.3.3 >/dev/null; done
eq "to'g'ri kirish hisobni noldan boshlaydi" "$(f "$(lg 901111114 1234 3.3.3.3)" ok)" True
for i in 1 2 3 4 5; do lg 901111115 000$i 4.4.4.4 >/dev/null; done
r=$(lg 901111115 1235 4.4.4.4); eq "5 xatodan keyin to'g'ri parol ham kutadi" "$(f "$r" ok)/$(f "$r" locked)" False/True
eq "xabarda daqiqa bor" "$(f "$r" error | grep -c "15 daqiqadan keyin")" 1
eq "boshqa IP'dan ham qulf" "$(f "$(lg 901111115 1235 5.5.5.5)" locked)" True
eq "qulf paytidagi urinish sanalmaydi (qulf cho'zilmaydi)" "$(q "select count(*) from app_private.login_attempts where phone='901111115'")" 5
ago 901111115 "16 minutes"; eq "15 daqiqadan keyin kiradi" "$(f "$(lg 901111115 1235 4.4.4.4)" ok)" True
for i in $(seq 1 20); do lg 901111116 00$i 6.6.6.6 >/dev/null; ago 901111116 "16 minutes"; done
eq "kuniga 20 xatodan keyin — 1 soat kutish" "$(f "$(lg 901111116 1236 6.6.6.6)" locked)" True
ago 901111116 "50 minutes"; eq "1 soatdan keyin yana 1 urinish" "$(f "$(lg 901111116 9999 6.6.6.6)" locked)" None
eq "…va yana kutadi" "$(f "$(lg 901111116 1236 6.6.6.6)" locked)" True
q "select public.set_short_password('00000000-0000-0000-0000-000000000006','4321')" >/dev/null
r=$(lg 901111116 4321 6.6.6.6); eq "yangi parol berilsa qulf ochiladi" "$(f "$r" ok)" True
lg 901111117 1237 7.7.7.7 >/dev/null; for i in 1 2 3 4 5 6; do lg 901111117 000$i 8.8.8.8 >/dev/null; done
eq "begona joydan urinishlar egasini qulflamaydi" "$(f "$(lg 901111117 1237 7.7.7.7)" ok)" True
eq "begona joy egasi kirgach ham qulf" "$(f "$(lg 901111117 0007 8.8.8.8)" locked)" True
q "insert into app_private.login_attempts(phone,ip,ok) select '9022222'||n,'9.9.9.9',false from generate_series(10,109) n" >/dev/null
eq "bitta joydan soatiga 100 xato — shu joy to'xtaydi" "$(f "$(lg 901111118 1238 9.9.9.9)" locked)" True
eq "boshqa joydan o'sha telefon kiradi" "$(f "$(lg 901111118 1238 9.9.9.8)" ok)" True
q "insert into app_private.login_attempts(phone,ip,ok,at) values('901111119','9.9.9.9',true,now()-interval '3 days')" >/dev/null
eq "shu joydan oldin kirgan xodim to'xtatilmaydi" "$(f "$(lg 901111119 1239 9.9.9.9)" ok)" True

q "insert into auth.users(id,email,encrypted_password) values('00000000-0000-0000-0000-000000000020','998901111130@accounts.newaction.invalid',extensions.crypt('1250',extensions.gen_salt('bf',8)))" >/dev/null
for i in $(seq 1 25); do lg 901111130 00$i 10.0.0.$i >/dev/null & done; wait
eq "bir vaqtda 25 ta urinishdan faqat 5 tasi tekshiriladi" "$(q "select count(*) from app_private.login_attempts where phone='901111130'")" 5

echo "— 2-bosqich (to'g'ridan-to'g'ri yo'l yopiladi)"
eq "yopilmasdan turib hech narsa o'zgarmagan" "$(direct 901111112 1232)" t
eq "hamma hisob yopildi" "$(q "select app_private.login_seal(true)")" 10
eq "eski yo'l bilan PIN o'tmaydi" "$(direct 901111112 1232)" f
r=$(lg 901111113 1233 1.1.1.1); k=$(f "$r" key); eq "to'g'ri parol — kalit beradi" "$(f "$r" ok)/${#k}" True/48
eq "kalit bilan kiriladi" "$(direct 901111113 $k)" t
eq "xato parol kalit bermaydi" "$(f "$(lg 901111113 9999 1.1.1.1)" key)" None
eq "qayta yopish hech narsani o'zgartirmaydi" "$(q "select app_private.login_seal(true)")" 0
q "select public.set_short_password('00000000-0000-0000-0000-000000000003','7777')" >/dev/null
eq "yangi parol: eskisi o'tmaydi" "$(f "$(lg 901111113 1233 1.1.1.1)" ok)" False
r=$(lg 901111113 7777 1.1.1.1); k2=$(f "$r" key); eq "yangi parol darhol ishlaydi va yopiladi" "$(f "$r" ok)/$(direct 901111113 7777)/$(direct 901111113 $k2)" True/f/t
eq "yangi parolda kalit ham yangi" "$([ "$k" != "$k2" ] && echo ha)" ha
q "insert into auth.users(id,email,encrypted_password) values('00000000-0000-0000-0000-000000000010','998901111120@accounts.newaction.invalid',extensions.crypt('1240',extensions.gen_salt('bf',4)))" >/dev/null
eq "yangi hisob navbatdagi tekshiruvda yopiladi" "$(q "select app_private.login_seal()")" 1
eq "yangi hisob kiradi" "$(f "$(lg 901111120 1240 1.1.1.1)" ok)" True

echo "— ruxsatlar va qaytarish"
for t in "select * from app_private.login_secrets" "select * from app_private.login_attempts" "select app_private.login_seal(true)"; do eq "anon: $t — taqiq" "$(q "set role anon; $t" | grep -c 'permission denied')" 1; done
q "insert into app_private.login_attempts(phone,ip,ok,at) values('901111111','1.1.1.1',false,now()-interval '31 days')" >/dev/null; lg 901111111 1231 1.1.1.1 >/dev/null
eq "eski urinishlar o'chadi" "$(q "select count(*) from app_private.login_attempts where at<now()-interval '30 days'")" 0
$PSQL -f "$R/tools/sql/2026-12-login-guard.rollback.sql" >/dev/null; eq "rollback xatosiz" "$?" 0
eq "rollback: hammaning amaldagi paroli joyida" "$(direct 901111112 1232)/$(direct 901111113 7777)/$(direct 901111116 4321)/$(direct 901111120 1240)" t/t/t/t
echo "NATIJA: $pass OK, $fail FAIL"; [ $fail = 0 ]
