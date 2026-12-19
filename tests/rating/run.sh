#!/usr/bin/env bash
# Xodimlar reytingi: director.html va supporter.html hisobi bir xilligini tekshiradi (soxta ma'lumot, Playwright).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
python3 "$ROOT/tests/rating/parity.py"
