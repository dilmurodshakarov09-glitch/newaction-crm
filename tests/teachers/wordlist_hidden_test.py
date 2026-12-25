"""Wordlist faqat ingliz tili ustozlarida (Dilmurod, 2026-12-22). Ishga tushirish: python3 tests/teachers/wordlist_hidden_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8795
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


DIRS = []


def grp(name, direction, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000, 'branch': '26-mikrorayon',
         'course': 'X', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction,
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def seed(g):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': DIRS}], 'history': []}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33'}],
          'enrollments': [{'id': 'e1', 'group': g['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}}],
          'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def open_att(br, g):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(g)))
    pg.goto(f'http://127.0.0.1:{PORT}/teacher.html')
    pg.wait_for_timeout(2500)
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '1110')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(500)
    pg.locator(f'[data-group="{g["name"]}"]').first.click()
    pg.wait_for_timeout(600)
    pg.locator('[data-gtab="Davomat"]').first.click()
    pg.wait_for_timeout(600)
    return pg


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        K = {'book': 'Go Getter', 'klevel': 1, 'kmod': 2}; E = {'course': 'Elementary', 'module': '3-modul'}
        for dirs, g, want in [(['Turk tili'], ('Turk tili', {}), False), (['Rus tili', 'Kids'], ('Rus tili', {}), False), (['Kids'], ('Kids', K), False), (['Kids'], ('Ingliz tili', E), False),
                              (['Ingliz tili', 'Kids'], ('Kids', K), True), (['Ingliz tili'], ('Ingliz tili', E), True), ([], ('Turk tili', {}), False), ([], ('Ingliz tili', E), True)]:
            DIRS[:] = dirs; tag = f'{dirs or "yo‘nalishsiz"} · guruh {g[0]}'
            pg = open_att(br, grp('G-w', g[0], g[1]))
            if g[0] == 'Ingliz tili': ck(tag + ': guruh ichidagi tab', (pg.locator('[data-gtab="Wordlist"]').count() == 1) == want)
            pg.locator('[data-view=more]').first.click(); pg.wait_for_timeout(500)
            ck(tag + (': Wordlist bor' if want else ': Wordlist yo‘q'), (pg.locator('[data-go=wlist]').count() == 1) == want and pg.locator('[data-go=rank]').count() == 1)
            if want: pg.locator('[data-go=wlist]').click(); pg.wait_for_timeout(400); ck(tag + ': ochiladi', pg.locator('iframe[title=Wordlist]').count() == 1)
            ck(tag + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
