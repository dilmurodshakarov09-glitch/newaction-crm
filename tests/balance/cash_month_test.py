"""Moliya: «Kassadagi qolgan summa» faqat tanlangan oy (oy boshidan), oldingi oylar qoldig‘i alohida ro‘yxatda; yangi yilda 0 dan.
python3 tests/balance/cash_month_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8797
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TK = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
TODAY = TK.strftime('%Y-%m-%d')
Y1 = (TK - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
FIRST = TODAY[:8] + '01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br, pin):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1,
            'directions': ['Ingliz tili', 'Kids', 'Rus tili', 'Turk tili']}


def grp(name, direction, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 60, 'price': 480000, 'branch': '21-mikrorayon',
         'course': 'Elementary', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction,
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def seed(sid, en_marks_today=False, old=None):
    reg = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '21-mikrorayon', '9007'),
                    staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '21-mikrorayon', '9008'),
                    staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'),
                    staff('T-1', 'Test Ustoz', 'O‘qituvchi', '+998 90 706 24 21', '21-mikrorayon', '1110')], 'history': []}
    groups = [grp('EN-1', 'Ingliz tili', {'module': '3-modul', 'part': 'a/b', 'skills': {'3': ['Grammar']}}),
              grp('KD-1', 'Kids', {'book': 'Go Getter', 'klevel': 1, 'kmod': 2})]
    m = {Y1: 'present'}
    if en_marks_today:
        m[TODAY] = 'present'
    if old:
        m[old] = 'present'
    sh = {'groups': groups,
          'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33'}, {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 44'}],
          'enrollments': [{'id': 'e1', 'group': 'EN-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': m},
                          {'id': 'e2', 'group': 'KD-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {Y1: 'present'}}],
          'events': [{'id': 'ev1', 'type': 'group-module', 'group': 'EN-1', 'lessonDate': Y1, 'date': Y1, 'topic': '3 a/b', 'at': Y1 + 'T10:00:00Z', 'actor': 'Test Ustoz'},
                     {'id': 'ev2', 'type': 'group-module', 'group': 'KD-1', 'lessonDate': Y1, 'date': Y1, 'topic': 'Go Getter 1 · 2-modul', 'at': Y1 + 'T10:00:00Z', 'actor': 'Test Ustoz'}],
          'marketingShares': {}}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}
    if sid:
        s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "if(seed.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def newpage(br, sd, url, w=1500, now=None):
    ctx = br.new_context(viewport={'width': w, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    if now: pg.clock.set_fixed_time(now)
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(sd))
    pg.goto(f'http://127.0.0.1:{PORT}/{url}')
    pg.wait_for_timeout(2500)
    return pg


B = '21-mikrorayon'
def row(i, d, a, m='Naqd', b=B): return {'id': i, 'date': d, 'name': 'T%s' % i, 'phone': '', 'group': 'EN-1', 'teacher': 'Test Ustoz', 'purpose': 'Kurs', 'staff': 'x', 'amount': a, 'branch': b, 'method': m, 'category': 'Boshqa', 'recipient': 'y', 'createdAt': d + 'T05:00:00.000Z'}
def data(sid):
    s = seed(sid)
    s['newActionFinanceMockV1'] = {'debts': [], 'payroll': [],
        'payments': [row(1, '2026-11-10', 1000000), row(2, '2026-12-01', 500000), row(3, '2026-12-20', 300000, 'Click'), row(4, '2026-12-20', 9000000, 'Naqd', '26-mikrorayon')],
        'expenses': [row(5, '2026-11-30', 400000), row(6, '2026-12-05', 200000)]}
    return s
CASH = "#fin-body [data-cash]"
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            for now, exp in (('2026-12-27T10:00:00+05:00', '600000'), ('2027-01-01T09:00:00+05:00', '0')):
                pg = newpage(br, data(sid), panel + '.html', 1400, now)
                pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(500)
                pg.evaluate("(b)=>{const s=document.querySelector('#fin-branch');s.value=b;s.dispatchEvent(new Event('change',{bubbles:true}))}", B); pg.wait_for_timeout(500)
                pg.evaluate("document.querySelector('#view-finance [data-fin-tab=payments]').click()"); pg.wait_for_timeout(600)
                g = lambda: pg.get_attribute(CASH, 'data-cash')
                t = pg.locator('.fin-detail-card', has=pg.locator('[data-cash]')).text_content()
                ck(f'{panel} {now[:7]}: joriy oy qoldig‘i', g() == exp and 'oy boshidan' in t, (g(), t))
                hist = pg.evaluate("[...document.querySelectorAll('[data-cash-m]')].map(p=>[p.dataset.cashM,p.querySelector('b').textContent.replace(/\\D/g,'')])")
                want = [['2026-11', '600000']] if exp != '0' else [['2026-12', '600000'], ['2026-11', '600000']]
                ck(f'{panel} {now[:7]}: oldingi oylar', hist == want, hist)
                ops = pg.evaluate("[...document.querySelectorAll('#fin-month option')].slice(0,2).map(o=>o.textContent)")
                ck(f'{panel} {now[:7]}: oy nomi to‘liq', ops == (['Dekabr 2026', 'Noyabr 2026'] if exp != '0' else ['Yanvar 2027', 'Dekabr 2026']), ops)
                last = pg.evaluate("[...document.querySelectorAll('[data-graph-month]')].pop().dataset.graphMonth")
                ck(f'{panel} {now[:7]}: grafik joriy oygacha', last == now[:7], last)
                if os.environ.get('SHOTS'):
                    pg.evaluate("document.querySelector('[data-cash-hist]').open=true"); pg.screenshot(path=f"{os.environ['SHOTS']}/cash_{panel}_{now[:7]}.png")
                if exp != '0':
                    sp = pg.evaluate("[...document.querySelector('[data-cash]').parentElement.querySelectorAll('details:not([data-cash-hist]) b')].map(b=>b.textContent.replace(/\\D/g,''))")
                    ck(panel + ': Naqd/Click/Terminal', sp == ['300000', '300000', '0'], sp)
                pg.select_option('#fin-month', '2026-11'); pg.wait_for_timeout(500)
                t = pg.locator('.fin-detail-card', has=pg.locator('[data-cash]')).text_content()
                ck(f'{panel} {now[:7]}: noyabr tanlansa', g() == '600000' and 'Noyabr 2026 · oy oxirida' in t, (g(), t))
                ck(f'{panel} {now[:7]}: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
