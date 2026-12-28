"""Lidlar doskasi: papka qulfi ochiq/yopiq holatda boshqa-boshqa rasm (emoji emas, SVG).
python3 tests/director/lead_lock_test.py"""
import json, os, re, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8795
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def st(i, name, role, br, ph):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': '900900', 'status': 'Faol', 'v': 1}


def lead(i, src, status='Lidda', video=None, br='26-mikrorayon'):
    x = {'id': i, 'name': 'Lid ' + str(i), 'phone': '+998 90 %03d 00 %02d' % (i, i), 'stage': 0, 'group': 'Kelgan', 'created': TODAY,
         'source': src, 'status': status, 'branch': br, 'creator': 'Test', 'lastNote': ''}
    if video:
        x['videoId'] = video
        x['videoTitle'] = 'Test video'
    return x


LEADS = [lead(1, 'Instagram', 'Faol', 'v1'), lead(2, 'Tavsiya', 'Faol', 'v1'), lead(3, 'Telefon'), lead(4, 'Walked by'),
         lead(5, 'Telegram', 'Sinov darsida', 'v1'), lead(6, 'Chegirma 20%'), lead(7, 'Old student')]


def seed(sid):
    reg = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 01'),
                    st('A-026', 'Test Admin', 'Administrator', '26-mikrorayon', '+998 90 000 00 02'),
                    st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03')], 'history': []}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg,
            'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
            'newActionDirectorLeadsDemoV1': {'leads': LEADS, 'deleted': [], 'sources': ['Walked by', 'Old student'], 'srcHidden': [], 'locks': {}, 'mkDemo': 1},
            'newActionVideoLibV1': {'list': [{'id': 'v1', 'title': 'Test video', 'date': TODAY, 'platforms': ['Instagram']}]},
            'newActionDirectorMarketingDemoV1': {'v': 2, 'campaigns': [], 'demoExpenses': [], 'reports': [], 'activations': {},
                                                 'discountSources': ['Chegirma 20%']},
            'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}


def init_js(s, extra=''):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1));%s}catch(e){}})()") % (json.dumps(s), extra)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            ctx = br.new_context(viewport={'width': 1500, 'height': 950}); pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
            pg.add_init_script(init_js(seed(sid)))
            pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html'); pg.wait_for_timeout(2500)
            pg.evaluate("showDirectorView('leads')"); pg.wait_for_timeout(700)
            lid = pg.get_attribute('.lead-lock', 'data-lock'); q = f'.lead-lock[data-lock="{lid}"]'
            snap = lambda: (pg.get_attribute(q, 'aria-pressed'), pg.get_attribute(q + ' path', 'd'), pg.get_attribute(q + ' rect', 'fill'))
            a = snap(); pg.click(q); pg.wait_for_timeout(300); b = snap()
            if os.environ.get('SHOTS'): pg.screenshot(path=f"{os.environ['SHOTS']}/lock_{panel}.png")
            pg.click(q); pg.wait_for_timeout(300); c = snap()
            ck(panel + ': bosilganda rasm o‘zgaradi', a[0] != b[0] and a[1] != b[1] and a[2] != b[2], (a, b))
            ck(panel + ': qayta bosilganda qaytadi', a == c, (a, c))
            ck(panel + ': JS xato yo‘q', not errs, errs); ctx.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
