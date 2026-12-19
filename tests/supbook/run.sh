#!/usr/bin/env bash
# Supporter qabul grafigi (supbook.js) va supporter.html dars jadvali/Qabul bo'limi testlari (Python Playwright, soxta ma'lumot).
# Ishlatish: tests/supbook/run.sh      (student.html dagi «Supporterga yozilish» testi: tests/student/run.sh ichida)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
node --check supbook.js
python3 tests/supbook/ui_test.py | tail -3
python3 tests/supbook/supporter_page_test.py | tail -3
