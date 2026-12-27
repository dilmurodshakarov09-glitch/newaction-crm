"""Xarajatlar: «Yangi xarajat» formasi yuqorida, jami kartasining o'ng tomonida; telefonda ostida.
python3 tests/balance/expense_form_place_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8795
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


def newpage(br, sd, url, w=1500):
    ctx = br.new_context(viewport={'width': w, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(sd))
    pg.goto(f'http://127.0.0.1:{PORT}/{url}')
    pg.wait_for_timeout(2500)
    return pg


CM = TODAY[:7]; NM = (TK.replace(day=1) + datetime.timedelta(days=32)).strftime('%Y-%m')
def data(sid):
    s = seed(sid); s['newActionFinanceMockV1'] = {'payments': [], 'debts': [], 'payroll': [], 'expenses': [{'id': 7, 'date': TODAY, 'name': 'Suv', 'staff': 'x', 'amount': 50000, 'branch': '26-mikrorayon', 'method': 'Naqd', 'reason': '', 'note': 'La Prima', 'category': 'Boshqa', 'createdAt': TODAY + 'T01:00:00.000Z', 'recipient': 'y'}]}
    return s
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            for w in (1840, 1280, 390):
                pg = newpage(br, data(sid), panel + '.html', w)
                pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(600)
                pg.evaluate("document.querySelector('#view-finance [data-fin-tab=expenses]').click()"); pg.wait_for_timeout(700)
                b = lambda q: pg.locator(q).bounding_box()
                c, f, v = b('.fin-expense-top .fin-detail-card'), b('#fin-add-expense'), b('.fin-expense-visuals')
                ok = (abs(f['y'] - c['y']) < 4 and f['x'] >= c['x'] + c['width']) if w > 1000 else f['y'] >= c['y'] + c['height']
                ck(f'{panel} {w}: forma joyi', ok and f['y'] + f['height'] <= v['y'] and f['x'] + f['width'] <= w and pg.locator('#fin-add-expense').count() == 1, (c, f, v))
                if os.environ.get('SHOTS'): pg.screenshot(path=f"{os.environ['SHOTS']}/ex_{panel}_{w}.png", full_page=True)
                if w == 1280:
                    if panel != 'manager' or pg.locator('#fe-table tbody tr td').count() > 1: ck(panel + ': izoh ro‘yxatda', panel != 'director' or 'Izoh: La Prima' in pg.inner_text('#fe-table'), pg.inner_text('#fe-table'))
                    pg.fill('#fin-add-expense [name=name]', 'Yangi yozuv'); pg.select_option('#fin-add-expense [name=category]', 'Boshqa')
                    for n, val in (('recipient', 'Ali'), ('amount', '20000'), ('reason', 'sinov')):
                        if pg.locator(f'#fin-add-expense [name={n}]').count(): pg.fill(f'#fin-add-expense [name={n}]', val)
                    pg.click('#fin-add-expense button.primary'); pg.wait_for_timeout(700)
                    e = pg.evaluate("JSON.parse(localStorage.getItem('newActionFinanceMockV1')).expenses.filter(x=>x.name==='Yangi yozuv')")
                    ck(panel + ': xarajat saqlanadi va ro‘yxatda', len(e) == 1 and e[0]['amount'] == 20000 and 'Yangi yozuv' in pg.inner_text('#fe-table') and pg.locator('.fin-expense-top #fin-add-expense').count() == 1, e)
                ck(f'{panel} {w}: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
