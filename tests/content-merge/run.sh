#!/usr/bin/env bash
# Darslar banki (newActionContentV1) server birlashtirish testlari — mahalliy Postgres, soxta ma'lumot.
# Ishlatish:  tests/content-merge/run.sh          (joriy SQL: item-merge + merge-guard)
#             tests/content-merge/run.sh old      (faqat eski item-merge — hodisani qayta hosil qiladi)
# Postgres buyrug'i: PSQL/CREATEDB/DROPDB o'zgaruvchilari (masalan PSQL="runuser -u postgres -- psql").
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PSQL="${PSQL:-psql}"; CREATEDB="${CREATEDB:-createdb}"; DROPDB="${DROPDB:-dropdb}"
DB="na_ct_test_$$"
$CREATEDB "$DB"; trap '$DROPDB "$DB" >/dev/null 2>&1 || true' EXIT
q(){ $PSQL -X -q -v ON_ERROR_STOP=1 -d "$DB" "$@"; }
q -c "do \$\$begin if not exists(select 1 from pg_roles where rolname='anon') then create role anon; end if; if not exists(select 1 from pg_roles where rolname='authenticated') then create role authenticated; end if; end\$\$"
export PGOPTIONS="-c client_min_messages=warning"
q < "$ROOT/tests/content-merge/stubs.sql"
q < "$ROOT/tools/sql/2026-12-content-item-merge.sql" >/dev/null
if [ "${1:-}" != "old" ]; then q < "$ROOT/tools/sql/2026-12-content-merge-guard.sql" >/dev/null; fi
unset PGOPTIONS
set +e; q -t -A < "$ROOT/tests/content-merge/merge.test.sql" > "/tmp/$DB.log" 2>&1; rc=$?; set -e
grep -E "^(psql:.*)?(NOTICE|ERROR|HINT|LINE)" "/tmp/$DB.log" | grep -v 'trigger "st_content_guard"' | sed -E 's/^psql:[^ ]+ //; s/^NOTICE:  //'; rm -f "/tmp/$DB.log"; exit $rc
