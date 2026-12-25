#!/usr/bin/env bash
# director.html darslar banki E2E testlari: Playwright + soxta Supabase + mahalliy Postgres (haqiqiy state_put/st_content_merge).
# Faqat soxta ma'lumot. Ishlatish:
#   tests/content-bank/run.sh                      (hamma ssenariylar)
#   tests/content-bank/run.sh B_fixed_oldsql ...   (tanlanganlari)
# Postgres buyrug'i: PSQL/CREATEDB/DROPDB (masalan PSQL="runuser -u postgres -- psql").
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PORT="${PORT:-8766}"
PSQL="${PSQL:-psql}"; CREATEDB="${CREATEDB:-createdb}"; DROPDB="${DROPDB:-dropdb}"
cd "$ROOT"
# 1) inline skriptlar sintaksisi
python3 - <<'EOF'
import re,subprocess,tempfile,os,sys
s=open('director.html',encoding='utf-8').read();bad=0;n=0
for m in re.finditer(r'<script(?:\s[^>]*)?>(.*?)</script>',s,re.S):
    if not m.group(1).strip():continue
    n+=1;f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8');f.write(m.group(1));f.close()
    r=subprocess.run(['node','--check',f.name],capture_output=True,text=True);os.unlink(f.name)
    if r.returncode:bad+=1;print('script',n,r.stderr[:400])
r=subprocess.run(['node','--check','content-seed.js'],capture_output=True,text=True);bad+=1 if r.returncode else 0
print('node --check: director.html %d ta inline skript + content-seed.js, xato: %d'%(n,bad));sys.exit(1 if bad else 0)
EOF
# 2) test bazasi
export NA_DB="na_dir_test_$$" PSQL
$CREATEDB "$NA_DB"
$PSQL -X -q -d "$NA_DB" -c "do \$\$begin if not exists(select 1 from pg_roles where rolname='anon') then create role anon; end if; if not exists(select 1 from pg_roles where rolname='authenticated') then create role authenticated; end if; end\$\$"
# 3) mahalliy server
python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null; $DROPDB "$NA_DB" >/dev/null 2>&1 || true' EXIT
sleep 1
BASE_URL="http://127.0.0.1:$PORT/" node tests/content-bank/content.test.js "$@"
