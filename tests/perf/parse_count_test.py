"""Panel ochilishida katta bo'lim (guruhlar va o'quvchilar, ~1,6 mln belgi) necha marta qayta o'qiladi (JSON.parse).
2026-12-26: «Xodimlar reytingi» har xodim va har mezon uchun qayta o'qib, ochilishni kuchsiz kompyuterda daqiqadan oshirgan.
Vaqt emas, son tekshiriladi — natija kompyuter tezligiga bog'liq emas.  Ishga tushirish: python3 tests/perf/parse_count_test.py"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data
from playwright.sync_api import sync_playwright
REPO = os.environ.get('REPO') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PORT = int(os.environ.get('PORT_', 8843)); LIMIT = 25
COUNT = """(()=>{const p=JSON.parse;window.__big=0;JSON.parse=function(s){if(typeof s==='string'&&s.length>1000000)window.__big++;return p.apply(this,arguments)}})();"""
db = data.build(); bad = 0
srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f, sid in (('director', 'dddddddd'), ('manager', 'ffffffff'), ('admin', '99999999')):
            c = b.new_context(); pg = c.new_page(); pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda x: x.abort())
            seed = {**db, 'newActionDemoOffV1': '1', 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}
            pg.add_init_script("(()=>{const s=%s;if(!localStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));localStorage.setItem('__s','1')}sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1))})();" % json.dumps(seed) + COUNT)
            pg.goto(f'http://127.0.0.1:{PORT}/{f}.html', wait_until='load', timeout=120000)
            pg.wait_for_function("()=>localStorage.getItem('newActionStaffRatingPubV1')", timeout=120000)
            n = pg.evaluate('()=>window.__big'); rows = pg.evaluate("()=>document.querySelectorAll('#r-rows tr').length"); ok = n <= LIMIT and rows > 5; bad += not ok
            print(('✓' if ok else '✗'), f'{f}: katta bo‘lim {n} marta o‘qildi (chegara {LIMIT}), reyting qatorlari {rows}', flush=True); c.close()
        b.close()
finally: srv.kill()
sys.exit(1 if bad else 0)
