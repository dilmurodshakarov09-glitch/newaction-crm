"""Ijara: «Oylik moliya» keyingi oy oynasida ochilsa ham joriy oy ijarasi ko'rinadi va shu yerdan to'lov kiritiladi.
python3 tests/rent/rent_month_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8794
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
B = '21-mikrorayon'
def data(sid):
    s = seed(sid)
    s['newActionPayrollDemoV1'] = {'approvals': [{'branch': B, 'month': CM, 'at': TODAY + 'T12:00:00+05:00', 'actor': 'Direktor', 'manual': True, 'rows': [{'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'accrued': 1000000, 'reward': 0, 'penalty': 0, 'advance': 0, 'studentsRevenue': 3000000, 'groups': [], 'detail': 'x'}]}]}
    s['newActionRentPlanV1'] = [{'id': 'a', 'branch': B, 'from': CM, 'amount': 13000000, 'only': True, 'by': 'Direktor', 'at': '1'}, {'id': 'b', 'branch': B, 'from': NM, 'amount': 13000000, 'only': False, 'by': 'Direktor', 'at': '2'}]
    s['newActionFinanceMockV1'] = {'payments': [], 'debts': [], 'payroll': [], 'expenses': [{'id': 77, 'date': TODAY, 'name': 'Arenda', 'staff': 'Filial menejeri', 'amount': 5000000, 'branch': B, 'method': 'Naqd', 'reason': '', 'category': 'Ijara', 'createdAt': TODAY + 'T01:00:00.000Z', 'recipient': 'x', 'sharedMarketing': False}]}
    return s
dg = lambda x: ''.join(c for c in x if c.isdigit())
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            sd = data(sid)
            for x in sd['newActionStaffRegistryV1']['list']:
                if x['id'] == sid and panel != 'director': x['branch'] = B
            pg = newpage(br, sd, panel + '.html')
            pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(700)
            if panel == 'director': pg.select_option('#fin-branch', B); pg.wait_for_timeout(500)
            pg.click('#view-finance [data-fin-tab="monthly"]'); pg.wait_for_timeout(700)
            M = lambda: {k: dg(v) for k, v in pg.evaluate("[...document.querySelectorAll('[data-rent-block] .fin-metrics article')].map(a=>[a.querySelector('small').textContent,a.querySelector('strong').textContent])")}
            ck(panel + ': oylik keyingi oy oynasida, ijara joriy oyniki', pg.input_value('[data-approved-month]') == NM and pg.input_value('[data-rent-month]') == CM, pg.input_value('[data-rent-month]'))
            ck(panel + ': Xarajatlardan kiritilgan 5 mln ayirilgan', M()['Ijara · berildi'] == '5000000' and M()['Ijara · qoldi'] == '8000000', M())
            pg.fill('#rent-pay-form [name=amount]', '3000000'); pg.click('#rent-pay-form button[type=submit]'); pg.wait_for_timeout(700)
            e = pg.evaluate("JSON.parse(localStorage.getItem('newActionFinanceMockV1')).expenses.filter(x=>x.rentId)")
            ck(panel + ': to‘lov shu yerdan kiritildi, Xarajatlarda bor', len(e) == 1 and e[0]['rentMonth'] == CM and e[0]['branch'] == B and M()['Ijara · qoldi'] == '5000000', (e, M()))
            if os.environ.get('SHOTS'): pg.locator('[data-rent-block]').screenshot(path=f"{os.environ['SHOTS']}/rent_{panel}.png")
            pg.select_option('[data-rent-month]', NM); pg.wait_for_timeout(300)
            x = pg.inner_text('[data-rent-block]')
            ck(panel + ': keyingi oy tanlansa — to‘lov yo‘q, oldingi oy qoldig‘i eslatmasi', pg.locator('#rent-pay-form').count() == 0 and M()['Ijara · qoldi'] == '13000000' and '5000000' in dg(pg.inner_text('[data-rent-debt]')) and pg.input_value('[data-approved-month]') == NM, x[:500])
            if panel == 'director':
                pg.fill('#rent-plan-form [name=amount]', '14000000'); pg.click('#rent-plan-form button[type=submit]'); pg.wait_for_timeout(600)
                ck('direktor keyingi oy summasini belgilaydi, oy tanlovi saqlanadi', pg.input_value('[data-rent-month]') == NM and M()['Ijara · berilishi kerak'] == '14000000', M())
            pg.click('[data-rent-pick]'); pg.wait_for_timeout(300)
            ck(panel + ': eslatmadagi «Ochish»', pg.input_value('[data-rent-month]') == CM and pg.locator('#rent-pay-form').count() == 1)
            pg.click('[data-approved-period="year"]'); pg.wait_for_timeout(400); pg.locator(f'[data-rent-go="{CM}"]').click(); pg.wait_for_timeout(500)
            ck(panel + ': o‘quv yilidan «Batafsil»', pg.input_value('[data-rent-month]') == CM and pg.input_value('[data-approved-month]') == CM)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
