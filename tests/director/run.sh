#!/usr/bin/env bash
# director.html testlari: Playwright (Chromium), prototip rejimi + soxta Supabase.
# Ishlatish:   tests/director/run.sh            (hammasi)
#              tests/director/run.sh bulut      (nomida "bulut" bo‘lgan testlar)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PORT="${PORT:-8766}"
cd "$ROOT"
# 1) inline skriptlar va content-seed.js sintaksisi
python3 - <<'PY'
import re,subprocess,tempfile,os,sys
s=open('director.html',encoding='utf-8').read();bad=0;n=0
for m in re.finditer(r'<script(\s[^>]*)?>(.*?)</script>',s,re.S):
    attrs=m.group(1) or ''
    if 'src=' in attrs or ('type=' in attrs and 'javascript' not in attrs and 'module' not in attrs):continue
    n+=1;f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8');f.write(m.group(2));f.close()
    r=subprocess.run(['node','--check',f.name],capture_output=True,text=True);os.unlink(f.name)
    if r.returncode:bad+=1;print('script',n,r.stderr[:400])
r=subprocess.run(['node','--check','content-seed.js'],capture_output=True,text=True)
if r.returncode:bad+=1;print('content-seed.js',r.stderr[:400])
print('node --check: director.html %d ta inline skript + content-seed.js, xato: %d'%(n,bad));sys.exit(1 if bad else 0)
PY
# 2) mahalliy server
python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
SRV=$!; trap 'kill $SRV 2>/dev/null' EXIT; sleep 1
BASE_URL="http://127.0.0.1:$PORT/" node tests/director/content.test.js "${1:-}"
