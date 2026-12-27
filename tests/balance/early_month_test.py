"""Joriy oy oyligi oy tugamasdan qo'lda kiritilsa (approvals[].manual) va to'lovlar o'quvchisiz «Umumiy kirim» bo'lsa:
Moliya bo'limlari ochiladi, keyingi oy oynasi ko'rinadi, 26-filial marketing ulushi qulflanmaydi. Soxta ma'lumot.
python3 tests/balance/early_month_test.py"""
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
T = [('Test Ustoz', 14300000, 5670000), ('Ikki Ustoz', 480000, 265000)]
def data(sid):
    s = seed(sid)
    s['newActionStaffRegistryV1']['list'].append(staff('T-2', 'Ikki Ustoz', 'O‘qituvchi', '+998 90 000 11 22', '26-mikrorayon', '2220'))
    s['newActionFinanceMockV1'] = {'payments': [{'id': f'u{i}', 'kind': 'payment', 'date': TODAY, 'name': 'Umumiy kirim · ' + n, 'note': '', 'group': '', 'course': '', 'phone': '', 'personId': '', 'enrollmentId': '',
        'amount': a, 'branch': '21-mikrorayon', 'method': 'Naqd', 'purpose': 'Kurs', 'teacher': n, 'staff': 'Direktor', 'createdAt': TODAY + 'T08:00:00.000Z', 'manual': True} for i, (n, a, _) in enumerate(T)], 'debts': [], 'expenses': [{'id': 's2', 'payrollWorker': 'Ikki Ustoz', 'payrollKind': 'salary', 'payrollMonth': (TK.replace(day=1) - datetime.timedelta(days=40)).strftime('%Y-%m'), 'date': (TK.replace(day=1) - datetime.timedelta(days=40)).strftime('%Y-%m-28'), 'branch': '21-mikrorayon', 'amount': 700000, 'name': 'Oylik to‘lov', 'category': 'Oylik to‘lov', 'recipient': 'Ikki Ustoz', 'method': 'Naqd', 'staff': 'Direktor', 'reason': ''}], 'payroll': []}
    PM = (TK.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')
    s['newActionPayrollDemoV1'] = {'approvals': [{'branch': '21-mikrorayon', 'month': (TK.replace(day=1) - datetime.timedelta(days=40)).strftime('%Y-%m'), 'at': TODAY + 'T12:00:00+05:00', 'actor': 'Direktor', 'manual': True, 'rows': [{'name': 'Ikki Ustoz', 'role': 'O‘qituvchi', 'accrued': 700000, 'reward': 0, 'penalty': 0, 'advance': 0, 'studentsRevenue': 900000, 'groups': [], 'detail': 'xarajat bilan yopilgan'}]}, {'branch': '21-mikrorayon', 'month': PM, 'at': TODAY + 'T12:00:00+05:00', 'actor': 'Direktor', 'manual': True, 'settled': True,
        'rows': [{'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'accrued': 8400000, 'reward': 0, 'penalty': 0, 'advance': 0, 'studentsRevenue': 17648000, 'groups': [], 'detail': 'oldin berilgan'}]}, {'branch': '21-mikrorayon', 'month': CM, 'at': TODAY + 'T13:00:00+05:00', 'actor': 'Direktor', 'manual': True,
        'rows': [{'name': n, 'role': 'O‘qituvchi', 'accrued': o, 'reward': 0, 'penalty': 0, 'advance': 0, 'studentsRevenue': a, 'groups': [], 'detail': 'Direktor jadvalidan kiritildi'} for n, a, o in T] + [{'name': n, 'role': r, 'accrued': o, 'reward': 0, 'penalty': 0, 'advance': 0, 'groups': [], 'detail': 'x'} for n, r, o in [('Menejer X', 'Filial menejeri', 8000000), ('Sup X', 'Supporter', 3000000), ('Admin X', 'Administrator', 2500000)]]}]}
    return s
dg = lambda x: ''.join(c for c in x if c.isdigit())
SHOT = os.environ.get('SHOTS')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = newpage(br, data(sid), panel + '.html')
            pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(700)
            if panel == 'director': pg.select_option('#fin-branch', '21-mikrorayon'); pg.wait_for_timeout(500)
            tabs = pg.eval_on_selector_all('#view-finance [data-fin-tab]', 'e=>e.filter(x=>x.offsetParent).map(x=>x.dataset.finTab)')
            for tb in tabs:
                pg.click(f'#view-finance [data-fin-tab="{tb}"]'); pg.wait_for_timeout(500)
                tx = dg(pg.inner_text('#fin-body'))
                if tb == 'payments': ck(panel + ': to‘lovlarda jami tushum', '14780000' in tx, tx[:200])
                if SHOT: pg.screenshot(path=f'{SHOT}/em_{panel}_{tb}.png')
            pg.click('#view-finance [data-fin-tab="monthly"]'); pg.wait_for_timeout(500)
            ck(panel + ': kiritilgan oylik oynasi o‘zi ochiladi', pg.eval_on_selector('[data-approved-month]', 'e=>e.value') == NM and 'Ikki Ustoz' in pg.inner_text('#fin-body'), pg.eval_on_selector('[data-approved-month]', 'e=>e.value'))
            pg.select_option('[data-approved-month]', CM); pg.wait_for_timeout(400)
            o = pg.inner_text('#approved-monthly')
            ck(panel + ': oldin berilgan oy — to‘liq yopilgan', 'To‘liq yopilgan · 1' in o and '8400000' in dg(o), o[:500])
            pg.click('[data-approved-period="year"]'); pg.wait_for_timeout(300)
            y = pg.evaluate("DirectorMonthlyRows.filter(r=>r.name==='Test Ustoz')")
            ck(panel + ': o‘quv yili — oldin berilgan oy hisobda', len(y) == 1 and y[0]['accrued'] == 8400000 and y[0]['settledSum'] == 8400000, y)
            pg.locator('[data-worker]', has_text='Test Ustoz').first.click(); pg.wait_for_timeout(300)
            ck(panel + ': yillik oynada «Berilgan» 8 400 000', dg(pg.locator('dialog[open] tbody tr').first.inner_text()).count('8400000') == 2, pg.inner_text('dialog[open]')[:400])
            pg.click('dialog[open] [data-close]')
            pg.evaluate("()=>{const b=document.querySelector('[data-approved-period=\\'month\\']');if(b)b.click();else document.querySelector('[data-approved-month]').dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(300)
            ck(panel + ': oldingi oy avansni to‘smaydi', pg.evaluate("m=>NA_ADV.openPrev('21-mikrorayon',m,'Test Ustoz').length", CM) == 0)
            pg.click('[data-early-go]'); pg.wait_for_timeout(400)
            ck(panel + ': shu oy oynasidan tugma bilan o‘tadi', pg.eval_on_selector('[data-approved-month]', 'e=>e.value') == NM)
            ck(panel + ': keyingi oy tanlovda bor', pg.locator(f'[data-approved-month] option[value="{NM}"]').count() == 1)
            pg.select_option('[data-approved-month]', NM); pg.wait_for_timeout(600)
            tx = dg(pg.inner_text('#fin-body')); full = pg.inner_text('#approved-monthly')
            ck(panel + ': oyliklar ko‘rinadi', '5670000' in tx and '265000' in tx and 'Ikki Ustoz' in full, full[:500])
            ck(panel + ': boshqa xodimlar', all(x in full for x in ('Menejer X', 'Sup X', 'Admin X')) and '8000000' in tx and '19435000' in tx, full[-900:])
            if panel != 'admin': ck(panel + ': tushum va foyda', '14300000' in tx and '8630000' in tx and '215000' in tx, full[:700])
            if SHOT: pg.screenshot(path=f'{SHOT}/em_{panel}_next.png', full_page=True)
            pg.locator('[data-worker]').first.click(); pg.wait_for_timeout(400)
            ck(panel + ': «Batafsil» ochiladi', pg.locator('dialog[open]').count() == 1); pg.keyboard.press('Escape')
            if panel == 'director':
                pg.locator('[data-worker]', has_text='Admin X').first.click(); pg.wait_for_timeout(300)
                pg.click('dialog[open] button.primary'); pg.wait_for_timeout(500)
                ck('oylik to‘liq yopildi', 'To‘liq yopilgan · 1' in pg.inner_text('#approved-monthly'))
                pg.click('#view-finance [data-fin-tab="expenses"]'); pg.wait_for_timeout(600)
                x = pg.inner_text('#fe-table')
                ck('Xarajatlar joriy oyda ochiladi', pg.eval_on_selector('#fin-month', 'e=>e.value') == CM)
                ck('xarajatlarda «Oylik to‘lov»', 'Oylik to‘lov · Admin X (Administrator)' in x and '2500000' in dg(x), x)
                if SHOT: pg.screenshot(path=f'{SHOT}/em_exp.png', full_page=True)
                pg.click('#fe-table [data-payment-menu-toggle]'); pg.locator('[data-fin-record="expenses"][data-action="delete"]:visible').first.click(); pg.wait_for_timeout(400)
                b = pg.locator('dialog[open] button').all_inner_texts(); print('   oyna:', b)
                pg.locator('dialog[open] button.danger, dialog[open] button.primary, dialog[open] button[type=submit]').last.click(); pg.wait_for_timeout(600)
                pg.click('#view-finance [data-fin-tab="monthly"]'); pg.wait_for_timeout(600)
                ck('xarajat olib tashlansa oylik qayta ochiladi', 'To‘liq yopilgan · 0' in pg.inner_text('#approved-monthly'), pg.inner_text('#approved-monthly')[:300])
                ck('marketing ulushi qulflanmagan', pg.evaluate("m=>{try{DirectorStore.shares?DirectorStore.shares(m,{'26-mikrorayon':50,'21-mikrorayon':50}):DirectorStore.setShares(m,{'26-mikrorayon':50,'21-mikrorayon':50});return 'ok'}catch(e){return e.message}}", CM) == 'ok')
            if panel != 'admin':
                PM = (TK.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')
                nm = lambda m: pg.evaluate("m=>new Date(+m.slice(0,4),+m.slice(5)-1,1).toLocaleDateString('uz-UZ',{month:'long',year:'numeric'})", m)
                pg.click('#view-finance [data-fin-tab="monthly"]'); pg.wait_for_timeout(400)
                pg.click('#view-finance [data-fin-tab="payroll"]'); pg.wait_for_timeout(600)
                ck(panel + ': mukofot/jarima — joriy oy', nm(CM) in pg.inner_text('#fp-adjust h3'), pg.inner_text('#fp-adjust h3'))
                pg.select_option('#fin-month', PM); pg.wait_for_timeout(600)
                ck(panel + ': o‘tgan oy tanlansa ham joriy oy', nm(CM) in pg.inner_text('#fp-adjust h3'), pg.inner_text('#fp-adjust h3'))
                w = pg.eval_on_selector('#fp-adj-form [name=worker]', 'e=>[...e.options].map(o=>o.value).filter(Boolean)[0]')
                pg.select_option('#fp-adj-form [name=worker]', w); pg.fill('#fp-adj-form [name=amount]', '50000'); pg.fill('#fp-adj-form [name=reason]', 'sinov'); pg.click('#fp-adj-form button'); pg.wait_for_timeout(500)
                a = pg.evaluate("JSON.parse(localStorage.newActionPayAdjustV1)")
                ck(panel + ': yozuv joriy oyga saqlandi', len(a) == 1 and a[0]['month'] == CM, a)
                ck(panel + ': ro‘yxatda ko‘rinadi', 'sinov' in pg.inner_text('#fp-adjust'))
            for v in ('home', 'reports', 'groups', 'students', 'employees', 'marketing'):
                pg.evaluate("v=>{try{showDirectorView(v)}catch(e){}}", v); pg.wait_for_timeout(350)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
