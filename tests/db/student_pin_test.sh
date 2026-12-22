#!/bin/bash
# O'quvchi paroli himoyasi (2026-12-22): vaqtinchalik lokal Postgres, soxta ma'lumot. Ishga tushirish: bash tests/db/student_pin_test.sh
set -u
R=$(cd "$(dirname "$0")/../.." && pwd)
PGB=$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1); [ -n "$PGB" ] || { echo "postgres topilmadi — o'tkazib yuborildi"; exit 0; }
T=$(mktemp -d /tmp/na-pintest.XXXXXX); chmod 755 "$T"; [ "$(id -u)" = 0 ] && chown postgres "$T"
run() { if [ "$(id -u)" = 0 ]; then su postgres -c "$*"; else bash -c "$*"; fi; }
run "$PGB/initdb -D $T/data -A trust -U postgres >/dev/null" && run "$PGB/pg_ctl -D $T/data -o '-p 55447 -k $T -c listen_addresses=' -l $T/log.txt start >/dev/null" || { echo "postgres ishga tushmadi"; exit 1; }
trap 'run "$PGB/pg_ctl -D $T/data stop -m fast >/dev/null"; rm -rf "$T"' EXIT
export PGHOST=$T PGPORT=55447 PGUSER=postgres PGDATABASE=postgres PGOPTIONS='-c client_min_messages=warning'
PSQL="psql -X -q -v ON_ERROR_STOP=1"; pass=0; fail=0
eq(){ if [ "$2" = "$3" ]; then echo "  OK   $1"; pass=$((pass+1)); else echo "  FAIL $1 (keldi: $2, kerak: $3)"; fail=$((fail+1)); fi; }
q(){ $PSQL -At -c "$1" 2>&1; }
$PSQL <<'S'
create role authenticated; create role anon;
create schema app_private; create schema auth;
create table app_private.app_state_store(key text primary key, data jsonb, version bigint default 1, updated_at timestamptz, updated_by uuid);
create table public.profiles(id uuid primary key, role text, phone text);
create table public.pw(id uuid, pw text);
create function auth.uid() returns uuid language sql stable as $$ select null::uuid $$;
create function app_private."current_role"() returns text language sql stable as $$ select nullif(current_setting('t.role',true),'') $$;
create function app_private.st_ctx() returns jsonb language sql stable as $$ select case when current_setting('t.role',true)='super_admin' then '{"mode":"full"}'::jsonb else jsonb_build_object('mode','branch','b',current_setting('t.b',true),'reals','["21","26"]'::jsonb) end $$;
create function app_private.st_ds_scope(d jsonb,b text,r jsonb) returns jsonb language sql stable as $$ select jsonb_build_object('vp',(select coalesce(jsonb_agg(x->>'id'),'[]') from jsonb_array_elements(d->'people') x where x->>'b'=b)) $$;
create function public.set_short_password(uid uuid, pw text) returns void language sql as $$ insert into public.pw values(uid,pw) $$;
insert into app_private.app_state_store(key,data) values('newActionDirectorSharedV1','{"people":[{"id":"p1","b":"26","phone":"+998 90 111 11 11","pin":"1111"},{"id":"p2","b":"21","phone":"+998 90 222 22 22","pin":"2222"},{"id":"p3","b":"26","phone":"+998 90 333 33 33"},{"id":"s1","b":"26","phone":"+998 90 444 44 44","pin":"4441"},{"id":"s2","b":"26","phone":"+998 90 444 44 44","pin":"4442"}]}'),('boshqa','{"people":[{"id":"p1","pin":"9"}]}');
insert into public.profiles values('11111111-1111-1111-1111-111111111111','student','+998901111111');
S
$PSQL -f "$R/tools/sql/2026-12-student-pin-guard.sql" >/dev/null || { echo "migratsiya xato"; exit 1; }
pin(){ q "select coalesce(x->>'pin','-') from app_private.app_state_store s, jsonb_array_elements(s.data->'people') x where key='newActionDirectorSharedV1' and x->>'id'='$1'"; }
set_(){ q "set t.role='$1'; set t.b='$2'; select public.student_pin_set($3)" | tail -1; }
put(){ q "update app_private.app_state_store set data=jsonb_set(data,'{people}',(select jsonb_agg(case when x->>'id'='$1' then x||'{\"pin\":\"$2\"}' else x end) from jsonb_array_elements(data->'people') x)), version=version+1 where key='newActionDirectorSharedV1'" >/dev/null; }
eq "admin parol beradi" "$(set_ admin 26 "'5555','p1','901111111'")" '{"saved": true, "updated": true}'
eq "CRM'da yangi parol" "$(pin p1)" 5555
eq "o'quvchi hisobi ham yangilandi" "$(q 'select pw from pw')" 5555
put p1 1111; eq "eskirgan panel eski parolni yozsa — o'zgarmaydi" "$(pin p1)" 5555
q "update app_private.app_state_store set data=jsonb_set(data,'{people}',(select jsonb_agg(x-'pin') from jsonb_array_elements(data->'people') x)) where key='newActionDirectorSharedV1'" >/dev/null
eq "parolsiz yozilsa ham tiklanadi" "$(pin p1)" 5555
put p3 3333; eq "birinchi parol qabul qilinadi" "$(pin p3)" 3333
put p3 3334; eq "keyin saqlash bilan o'zgarmaydi" "$(pin p3)" 3333
eq "eski oyna (faqat telefon)" "$(set_ manager 21 "'2223',null,'902222222'")" '{"saved": true, "updated": false}'
eq "telefon bo'yicha topildi" "$(pin p2)" 2223
eq "umumiy telefon, id'siz — rad" "$(q "set t.role='admin'; set t.b='26'; select public.student_pin_set('7777',null,'904444444')" | grep -c aniqlanmadi)" 1
set_ admin 26 "'7777','s2','904444444'" >/dev/null; eq "umumiy telefon, id bilan — faqat o'ziniki" "$(pin s1)/$(pin s2)" 4441/7777
eq "boshqa filial — rad" "$(q "set t.role='admin'; set t.b='26'; select public.student_pin_set('9999','p2')" | grep -c 'boshqa filialda')" 1
eq "o'qituvchi — rad" "$(q "set t.role='teacher'; select public.student_pin_set('9999','p1')" | grep -c 'Ruxsat')" 1
eq "3 raqam — rad" "$(q "set t.role='super_admin'; select public.student_pin_set('999','p1')" | grep -c 'aynan 4')" 1
eq "rad etilganlar hech narsani o'zgartirmadi" "$(pin p1)/$(pin p2)" 5555/2223
eq "boshqa kalitga tegmaydi" "$(q "update app_private.app_state_store set version=9 where key='boshqa'; select data->'people'->0->>'pin' from app_private.app_state_store where key='boshqa'")" 9
$PSQL -f "$R/tools/sql/2026-12-student-pin-guard.rollback.sql" >/dev/null; put p1 1212; eq "rollback" "$(pin p1)" 1212
echo "NATIJA: $pass OK, $fail FAIL"; [ $fail = 0 ]
