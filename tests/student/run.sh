#!/usr/bin/env bash
# student.html testlari: soxta Supabase bilan Playwright (Chromium).
# Ishlatish:   tests/student/run.sh            (faqat joriy student.html)
#              OLD=main tests/student/run.sh   (eski versiya bilan taqqoslash: git'dagi main nusxasi ham sinaladi)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PORT="${PORT:-8765}"
cd "$ROOT"
# 1) inline skriptlar sintaksisi
python3 - <<'EOF'
import re,subprocess,tempfile,os,sys
s=open('student.html',encoding='utf-8').read();bad=0
for i,m in enumerate(re.finditer(r'<script(?: type="text/na-defer")?>(.*?)</script>',s,re.S)):
    f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8');f.write(m.group(1));f.close()
    r=subprocess.run(['node','--check',f.name],capture_output=True,text=True);os.unlink(f.name)
    if r.returncode:bad+=1;print('script',i,r.stderr[:400])
print('node --check: %d ta inline skript, xato: %d'%(i+1,bad));sys.exit(1 if bad else 0)
EOF
# 2) mahalliy server
python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1 &
SRV=$!; trap 'kill $SRV 2>/dev/null' EXIT; sleep 1
if [ -n "${OLD:-}" ]; then export OLD_HTML="$(mktemp --suffix=.html)"; git show "$OLD:student.html" > "$OLD_HTML"; fi
BASE_URL="http://127.0.0.1:$PORT/" node tests/student/sync.test.js "${1:-}"
node tests/student/answer_check_test.js
python3 tools/gen_student_seed_check.py --check
BASE_URL="http://127.0.0.1:$PORT/" node tests/student/seed.test.js
BASE_URL="http://127.0.0.1:$PORT/" node tests/student/supbook.test.js
BASE_URL="http://127.0.0.1:$PORT/" node tests/student/fast_open.test.js
