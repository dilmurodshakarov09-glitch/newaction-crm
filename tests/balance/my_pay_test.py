"""Xodimning o'z paneli: «Joriy oylik» 2027-yil yanvargacha 0, «Tasdiqlangan oylik» = menejer/direktordagi «Oylik moliya» (Dilmurod, 2026-12-29).
Soxta ma'lumot, haqiqiy bazaga ulanmaydi. Soat 2026-12-29 va 2027-01-15 ga qo'yiladi.   python3 tests/balance/my_pay_test.py [teacher|supporter|office|marketing …]   (SHOTS=papka)"""
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PART = sys.argv[1:] or ['teacher', 'supporter', 'office', 'marketing']
PORT = int(os.environ.get('PORT_', '8841')) + (sum(map(ord, PART[0])) % 50 if len(PART) == 1 else 0); SHOT = os.environ.get('SHOTS')
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
B21, B26 = '21-mikrorayon', '26-mikrorayon'
DEC, JAN = '2026-12-29T12:00:00+05:00', '2027-01-15T12:00:00+05:00'


def ck(n, c, e=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(e)[:900])
    c or fails.append(n)


st = lambda i, n, r, ph, b, pos=None: {'id': i, 'name': n, 'role': r, 'position': pos or r, 'phone': ph, 'branch': b, 'pin': '9009', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}
STAFF = [st('DR', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz'), st('FM', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', B21),
         st('AD', 'Test Admin', 'Administrator', '+998 90 000 00 02', B21), st('SU', 'Test Supporter', 'Supporter', '+998 90 000 00 04', B21),
         st('T1', 'Ikki Filial Ustoz', 'O‘qituvchi', '+998 90 000 00 05', B26), st('T2', 'Boshqa Ustoz', 'O‘qituvchi', '+998 90 000 00 06', B21)]
row = lambda n, r, a, rw=0, p=0, adv=0, groups=None: {'name': n, 'role': r, 'accrued': a, 'reward': rw, 'penalty': p, 'advance': adv, 'studentsRevenue': 0, 'detail': 'x',
                                                    'groups': groups or []}
adj = lambda i, w, k, n, m, at, b=B21: {'id': i, 'worker': w, 'kind': k, 'amount': n, 'month': m, 'at': at, 'date': at[:10], 'branch': b, 'reason': 'sabab-' + i, 'by': 'Filial menejeri', 'role': 'x'}
pay = lambda i, w, k, n, m, b=B21: {'id': i, 'payrollWorker': w, 'payrollKind': k, 'payrollMonth': m, 'date': m + '-15', 'branch': b, 'amount': n, 'name': 'x', 'category': 'Avans', 'recipient': w, 'method': 'Naqd', 'staff': 'Test Menejer', 'createdAt': m + '-15T10:00:00Z'}
marks = {'2026-12-22': 'present', '2026-12-24': 'present', '2027-01-05': 'present', '2027-01-07': 'late', '2027-01-12': 'absent'}
grp = lambda n, b: {'days': ['tue', 'thu', 'sat'], 'name': n, 'room': '1', 'time': '08:00', 'duration': 90, 'price': 480000, 'branch': b, 'course': 'Elementary', 'status': 'Faol', 'teacher': 'Ikki Filial Ustoz', 'teacherId': 'T1',
                    'capacity': 12, 'direction': 'Ingliz tili', 'startDate': '2026-12-01', 'endDate': '2027-10-01', 'module': '3-modul', 'part': 'a/b', 'skills': {'3': ['Grammar']}}
DATA = {
    'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': {'list': STAFF, 'history': []},
    'newActionDirectorSharedV1': {'groups': [grp('G21', B21), grp('G26', B26)], 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33'}, {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 44'}],
                                  'enrollments': [{'id': 'e1', 'group': 'G21', 'joined': '2026-12-01', 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': marks}, {'id': 'e2', 'group': 'G26', 'joined': '2026-12-01', 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': marks}],
                                  'events': [], 'marketingShares': {}},
    'newActionAttendanceV2': {'records': {f'{w}|{d}': {'in1': '08:50', 'out1': '13:00'} for w in ('AD', 'SU') for d in ('2026-12-22', '2026-12-23', '2027-01-05', '2027-01-06', '2027-01-07')},
                              'schedules': {w: {'days': [1, 2, 3, 4, 5, 6]} for w in ('AD', 'SU')}, 'history': []},
    'newActionEmployeeRoadmapDemoV1': {'rm2Seeded': 1, 'tasks': [], 'teacher': [{'grade': 'A', 'rate': 40}], 'supporter': [{'grade': 'A', 'rate': 2500000}],
                                       'assignments': {'supporter|Test Supporter': {'approvedCategory': {'grade': 'A', 'rate': 2500000}, 'fix': 2500000}}},
    'newActionDirectorSettingsDemoV1': {'rooms': [], 'courses': [], 'holidays': [{'date': '2027-01-01', 'name': 'Yangi yil'}]},
    'newActionPayrollDemoV1': {'staff': {'Test Admin': {'fixed': 2500000}, 'Test Supporter': {'fixed': 2500000}, 'Marketing menejer': {'fixed': 4000000}}, 'managerRates': {B21: {'amounts': {'0–100': 5000000}, 'percent': 2}},
                               'salaryVisibility': {}, 'approvals': [
        {'branch': B21, 'month': '2026-10', 'at': '2026-10-31T13:00:00.000Z', 'manual': True, 'settled': True, 'actor': 'Test Direktor', 'rows': [row('Boshqa Ustoz', 'O‘qituvchi', 2000000)]},
        {'branch': B21, 'month': '2026-11', 'at': '2026-11-30T13:00:00.000Z', 'actor': 'Test Direktor', 'rows': [row('Boshqa Ustoz', 'O‘qituvchi', 2400000, 100000, 50000), row('Test Supporter', 'Supporter', 1700000), row('Test Admin', 'Administrator', 1900000, 0, 0, 200000)]},
        {'branch': B21, 'month': '2026-12', 'at': '2026-12-27T08:00:00.000Z', 'manual': True, 'actor': 'Test Direktor', 'rows': [
            row('Ikki Filial Ustoz', 'O‘qituvchi', 1500000), row('Boshqa Ustoz', 'O‘qituvchi', 3333000), row('Test Admin', 'Administrator', 2100000), row('Test Supporter', 'Supporter', 1800000), row('Test Menejer', 'Filial menejeri', 8000000), row('Marketing menejer', 'Marketing', 1200000)]},
        {'branch': B26, 'month': '2026-12', 'at': '2026-12-27T17:00:00.000Z', 'manual': True, 'actor': 'Test Direktor', 'rows': [row('Ikki Filial Ustoz', 'O‘qituvchi', 900000), row('Marketing menejer', 'Marketing', 1300000)]}]},
    'newActionPayAdjustV1': [
        adj('t1b', 'Ikki Filial Ustoz', 'bonus', 210000, '2026-12', '2026-12-10T10:00:00Z'), adj('t1f', 'Ikki Filial Ustoz', 'fine', 50000, '2026-12', '2026-12-28T10:00:00Z'), adj('t2b', 'Boshqa Ustoz', 'bonus', 77000, '2026-12', '2026-12-28T10:00:00Z'),
        adj('adb', 'Test Admin', 'bonus', 110000, '2026-12', '2026-12-11T10:00:00Z'), adj('suf', 'Test Supporter', 'fine', 30000, '2026-12', '2026-12-12T10:00:00Z'), adj('fmf', 'Filial menejeri', 'fine', 40000, '2026-12', '2026-12-12T10:00:00Z'),
        adj('n1', 'Boshqa Ustoz', 'fine', 50000, '2026-11', '2026-11-20T10:00:00Z'), adj('n2', 'Boshqa Ustoz', 'bonus', 70000, '2026-11', '2026-12-02T10:00:00Z'),
        adj('j1', 'Ikki Filial Ustoz', 'bonus', 60000, '2027-01', '2027-01-10T10:00:00Z'), adj('j2', 'Test Admin', 'bonus', 90000, '2027-01', '2027-01-10T10:00:00Z'), adj('j3', 'Test Supporter', 'fine', 20000, '2027-01', '2027-01-10T10:00:00Z')],
    'newActionFinanceMockV1': {'payments': [], 'debts': [], 'payroll': [], 'expenses': [
        pay('a1', 'Ikki Filial Ustoz', 'advance', 300000, '2026-12'), pay('a2', 'Ikki Filial Ustoz', 'advance', 120000, '2026-12', B26), pay('a3', 'Test Admin', 'advance', 250000, '2026-12'), pay('a4', 'Test Supporter', 'advance', 400000, '2026-12'),
        pay('a5', 'Test Menejer', 'advance', 1000000, '2026-12'), pay('s1', 'Boshqa Ustoz', 'salary', 1000000, '2026-11'), pay('s2', 'Test Supporter', 'salary', 1700000, '2026-11'), pay('j9', 'Test Admin', 'advance', 100000, '2027-01')]},
}
KEEP = ['newActionPayrollDemoV1', 'newActionPayAdjustV1', 'newActionFinanceMockV1', 'newActionEmployeeRoadmapDemoV1', 'newActionAttendanceV2']


def page(br, panel, sid, now, w=1400, data=None):
    d = dict(DATA, **(data or {})); sess = {'staffId': sid, 'v': 1, 'at': 1}
    if panel in ('director', 'manager', 'admin'): d['newActionAuthSessionV1'] = sess
    pg = br.new_context(viewport={'width': w, 'height': 900}, device_scale_factor=2 if SHOT else 1).new_page(); pg.errs = []
    pg.clock.install(time=now); pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script("(()=>{const s=%s,a=%s;if(!sessionStorage.__s){for(const k in s)localStorage.setItem(k,typeof s[k]=='string'?s[k]:JSON.stringify(s[k]));sessionStorage.__s=1}"
                       "if(a)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(a));if(location.pathname==='/marketing.html')sessionStorage.setItem('naMarketingManagerDemoSession','1')})()" % (json.dumps(d), json.dumps(sess if 'newActionAuthSessionV1' in d else None)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html'); pg.wait_for_timeout(2300)
    if panel in ('teacher', 'supporter'):
        ph = [x for x in STAFF if x['id'] == sid][0]['phone'][5:]
        pg.fill('input[name=phone]', ph); pg.fill('input[name=pin]', '9009'); pg.locator('button:visible:has-text("Kirish")').first.click(); pg.wait_for_timeout(1500)
    return pg


def pay_tab(pg):
    if pg.locator('button[data-view=salary]:visible').count(): pg.locator('button[data-view=salary]:visible').first.click(); return
    pg.click('button[data-view=more]'); pg.wait_for_timeout(300); pg.locator('button:visible', has_text='Oylik').first.click()


def shot(pg, n, full=True):
    SHOT and pg.screenshot(path=f'{SHOT}/{n}.png', full_page=full)


dg = lambda x: int(''.join(c for c in str(x) if c.isdigit()) or 0)
SNAP = "ks=>Object.fromEntries(ks.map(k=>[k,JSON.parse(localStorage.getItem(k))]))"
same = lambda pg, was=None: pg.evaluate("([ks,s])=>ks.filter(k=>JSON.stringify(JSON.parse(localStorage.getItem(k)))!==JSON.stringify(s[k]))", [KEEP, was or {k: DATA[k] for k in KEEP}])
MP = """()=>Object.fromEntries([...document.querySelectorAll('[data-my-pay]')].filter(e=>e.offsetParent).map(e=>[e.dataset.myPay,Object.fromEntries([...e.querySelectorAll('[data-mp]')].map(x=>[x.dataset.mp,Number(x.textContent.replace(/\\D/g,''))]))]))"""
CUR = "()=>{const e=[...document.querySelectorAll('[data-pay-cur]')].find(e=>e.offsetParent);return e?[Number(e.textContent.replace(/\\D/g,'')),e.textContent]:null}"


def reference(br, now):
    """Direktor «Oylik moliya» dagi haqiqiy hisob: (ism, oy, filial) -> tasdiqlangan, bonus, jarima, avans, to'lanadigan."""
    out = {}
    pg = page(br, 'director', 'DR', now)
    pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(500)
    for b in (B21, B26):
        pg.select_option('#fin-branch', b); pg.click('#view-finance [data-fin-tab=monthly]'); pg.wait_for_timeout(400)
        pg.select_option('[data-approved-month]', '2027-01'); pg.wait_for_timeout(400)
        for r in pg.evaluate("""()=>DirectorMonthlyRows.map((r,i)=>{const b=document.querySelector(`#approved-monthly [data-worker="${i}"]`);b.click();const d=document.querySelector('dialog[open]'),g=t=>{const p=[...d.querySelectorAll('.gp-fields>p')].find(p=>p.textContent.startsWith(t));return Number(p.querySelector('b').textContent.replace(/\\D/g,''))};
             const o={name:r.name,month:r.month,accrued:g('Tasdiqlangan oyligi'),reward:g('Bonus'),penalty:g('Jarimasi'),advance:g('Avansi'),left:g('Qolgan summa'),due:Number(b.closest('tr').querySelector('[data-due]').textContent.replace(/\\D/g,''))};d.remove();return o})"""):
            out[(r['name'], r['month'], b)] = r
    pg.context.close(); return out


def equal(n, got, ref, name, months):
    want = {f'{m}|{b}': {k: ref[(name, m, b)][k] for k in ('accrued', 'reward', 'penalty', 'advance', 'left')} for m, b in months}
    g = {k: {x: v.get(x) for x in ('accrued', 'reward', 'penalty', 'advance', 'left')} for k, v in got.items()}
    ck(n, g == want and all(ref[(name, m, b)]['left'] == ref[(name, m, b)]['due'] for m, b in months), f'panel={g}\nkutilgan={want}')


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        ref = reference(br, DEC)
        ck('solishtirish manbasi: menejer hisobi kutilgandek', ref[('Ikki Filial Ustoz', '2026-12', B21)]['left'] == 1500000 + 210000 - 50000 - 300000 and ref[('Boshqa Ustoz', '2026-11', B21)]['left'] == 1520000 and ref[('Test Menejer', '2026-12', B21)]['left'] == 6960000, ref)

        if 'teacher' in PART:
            pg = page(br, 'teacher', 'T1', DEC, 390)
            pay_tab(pg); pg.wait_for_timeout(400)
            c = pg.evaluate(CUR); ck('ustoz, dekabr: joriy oylik 0', c and c[0] == 0, c)
            t = pg.inner_text('body'); ck('ustoz, dekabr: yanvardan hisoblanishi yozilgan', 'yanvardan' in t, t[:700])
            ck('ustoz, dekabr: joriy oylikda dekabr bonusi, jarimasi, avansi yo‘q', not any(x in t.replace('\xa0', ' ').replace(',', ' ') for x in ('210 000', '50 000', '300 000', '160 000')), t[:700]); shot(pg, 't_dec_cur')
            pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(400)
            equal('ustoz, dekabr: ikkala filialdagi tasdiqlangan oyligi menejerdagidek', pg.evaluate(MP), ref, 'Ikki Filial Ustoz', [('2026-12', B21), ('2026-12', B26)])
            t = pg.inner_text('body'); ck('ustoz: bonus/jarima sababi ko‘rinadi', 'sabab-t1b' in t and 'sabab-t1f' in t, t[:900])
            ck('ustoz: boshqa xodimning ismi va oyligi yo‘q', 'Boshqa Ustoz' not in t and not any(x in t.replace('\xa0', ' ').replace(',', ' ') for x in ('3 333 000', '77 000', '8 000 000')), t[:900])
            ck('ustoz: ma’lumotga yozilmadi', same(pg) == [], same(pg)); ck('ustoz: JS xato yo‘q', not pg.errs, pg.errs); shot(pg, 't_dec_ap'); pg.context.close()

            pg = page(br, 'teacher', 'T2', DEC, 390)
            pay_tab(pg); pg.wait_for_timeout(300); pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(300)
            ck('ustoz 2: oylar ro‘yxati', pg.evaluate("[...document.querySelector('#ap-month').options].map(o=>o.value)") == ['2026-12', '2026-11', '2026-10'], pg.evaluate("[...document.querySelector('#ap-month').options].map(o=>o.value)"))
            pg.select_option('#ap-month', '2026-11'); pg.wait_for_timeout(300); g = pg.evaluate(MP)
            equal('ustoz 2, noyabr: tasdiqdan keyingi bonus qo‘shiladi, oldingisi ikki marta emas', g, ref, 'Boshqa Ustoz', [('2026-11', B21)]); ck('ustoz 2: oylik sifatida berilgan', g.get('2026-11|' + B21, {}).get('paid') == 1000000, g)
            pg.select_option('#ap-month', '2026-10'); pg.wait_for_timeout(300); g = pg.evaluate(MP).get('2026-10|' + B21, {}); ck('ustoz 2, oktabr: yopilgan oy, qolgan 0', g.get('accrued') == 2000000 and g.get('left') == 0, g); pg.context.close()

            pg = page(br, 'teacher', 'T1', DEC, 390, {'newActionPayrollDemoV1': dict(DATA['newActionPayrollDemoV1'], salaryVisibility={B26 + '|Ikki Filial Ustoz': False})})
            pay_tab(pg); pg.wait_for_timeout(300)
            t = pg.inner_text('body'); ck('menejer yashirgan joriy oylik yashirinligicha qoladi', 'Joriy oylik yashirilgan' in t, t[:500])
            pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(300); ck('…tasdiqlangan oylik ko‘rinadi', len(pg.evaluate(MP)) == 2, pg.evaluate(MP)); pg.context.close()

            pg = page(br, 'teacher', 'T1', DEC, 390, {k: {} for k in ('newActionPayrollDemoV1', 'newActionFinanceMockV1')} | {'newActionPayAdjustV1': []})
            pay_tab(pg); pg.wait_for_timeout(300); pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(300)
            t = pg.inner_text('body'); ck('server oylikni bermasa: xato emas, tushunarli yozuv', 'Hali tasdiqlangan oylik yo‘q' in t and not pg.errs, t[:500] + str(pg.errs)); pg.context.close()

            pg = page(br, 'teacher', 'T1', JAN, 390); pay_tab(pg); pg.wait_for_timeout(400)
            c = pg.evaluate(CUR); ck('ustoz, yanvar: 2 guruh × 3 dars × 16 000 + yanvar bonusi 60 000 (dekabrniki emas)', c and c[0] == 156000, c); ck('ustoz, yanvar: izoh yo‘q', 'yanvardan' not in pg.inner_text('body')); shot(pg, 't_jan_cur')
            pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(300); equal('ustoz, yanvar: dekabr oyligi tasdiqlanganda turadi', pg.evaluate(MP), ref, 'Ikki Filial Ustoz', [('2026-12', B21), ('2026-12', B26)]); pg.context.close()

        if 'supporter' in PART:
            pg = page(br, 'supporter', 'SU', DEC, 390)
            h = pg.evaluate("()=>[...document.querySelectorAll('.sp-quad article')].map(a=>a.textContent)"); ck('supporter, dekabr: bosh sahifada joriy oylik 0, ishlangan kun qoladi', 'Joriy oylik0' in h[1].replace(' ', '').replace('Joriyoylik', 'Joriy oylik') and h[0].endswith('2/27'), h)
            pay_tab(pg); pg.wait_for_timeout(400)
            c = pg.evaluate(CUR); t = pg.inner_text('body'); ck('supporter, dekabr: joriy oylik 0 va izoh', c and c[0] == 0 and 'yanvardan' in t, (c, t[:600])); shot(pg, 's_dec_cur')
            ck('supporter, dekabr: joriy oylikda jarima/avans yo‘q', not any(x in t.replace('\xa0', ' ').replace(',', ' ') for x in ('30 000', '400 000')), t[:700])
            pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(300)
            equal('supporter, dekabr: tasdiqlangan oyligi menejerdagidek (davomatdan qayta hisoblanmaydi)', pg.evaluate(MP), ref, 'Test Supporter', [('2026-12', B21)]); shot(pg, 's_dec_ap')
            pg.select_option('#ap-month', '2026-11'); pg.wait_for_timeout(300); g = pg.evaluate(MP).get('2026-11|' + B21, {}); ck('supporter, noyabr: to‘liq to‘langan', g.get('accrued') == 1700000 and g.get('paid') == 1700000 and g.get('left') == 0, g)
            ck('supporter: ma’lumotga yozilmadi, JS xato yo‘q', same(pg) == [] and not pg.errs, (same(pg), pg.errs)); pg.context.close()

            pg = page(br, 'supporter', 'SU', JAN, 390); pay_tab(pg); pg.wait_for_timeout(400)
            c = pg.evaluate(CUR); ck('supporter, yanvar: 3 × 100 000 − yanvar jarimasi 20 000', c and c[0] == 280000, c); pg.context.close()

        if 'office' in PART:
            pg = page(br, 'admin', 'AD', DEC); W = pg.evaluate(SNAP, KEEP); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(300); pg.click('#view-finance [data-fin-tab=payroll]'); pg.wait_for_timeout(500)
            c = pg.evaluate(CUR); t = pg.inner_text('#fin-body'); ck('admin, dekabr: joriy ish haqi 0 va izoh', c and c[0] == 0 and 'yanvardan' in t, (c, t[:600]))
            g = pg.evaluate(MP); equal('admin, dekabr va noyabr: tasdiqlangan oyligi menejerdagidek', g, ref, 'Test Admin', [('2026-12', B21), ('2026-11', B21)])
            t = pg.evaluate("()=>{const c=document.querySelector('#fin-body').cloneNode(true);c.querySelector('#fp-advance')?.remove();return c.textContent}"); ck('admin: oylik blokida boshqa xodim yo‘q (avans berish bo‘limi alohida)', not any(n in t for n in ('Ikki Filial Ustoz', 'Boshqa Ustoz', 'Test Supporter')), t[:900]); ck('admin: ma’lumotga yozilmadi, JS xato yo‘q', same(pg, W) == [] and not pg.errs, (same(pg, W), pg.errs)); shot(pg, 'a_dec'); pg.context.close()

            PREV = "()=>DirectorPayrollPreview.rows.map(r=>[r.name,r.accrued,r.reward||0,r.penalty||0])"
            pg = page(br, 'manager', 'FM', DEC); W = pg.evaluate(SNAP, KEEP); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(300); pg.click('#view-finance [data-fin-tab=payroll]'); pg.wait_for_timeout(500)
            c = pg.evaluate(CUR); t = pg.inner_text('#fin-body'); ck('menejer, dekabr: o‘z joriy oyligi 0 va izoh', c and c[0] == 0 and 'yanvardan' in t, (c, t[:900]))
            equal('menejer, dekabr: o‘z tasdiqlangan oyligi', pg.evaluate(MP), ref, 'Test Menejer', [('2026-12', B21)])
            P = {r[0]: r[1:] for r in pg.evaluate(PREV)}; ck('menejer: filial hisobi va tasdiqlash manbasi o‘zgarmagan', P.get('Test Admin', [0])[0] > 0 and P.get('Filial menejeri', [0])[0] == 5000000 and P['Ikki Filial Ustoz'][1] == 210000 and 'Test Supporter' in t, P)
            ck('menejer: ma’lumotga yozilmadi, JS xato yo‘q', same(pg, W) == [] and not pg.errs, (same(pg, W), pg.errs)); shot(pg, 'm_dec'); pg.context.close()

            pg = page(br, 'director', 'DR', DEC); pg.evaluate("showDirectorView('finance')"); pg.select_option('#fin-branch', B21); pg.click('#view-finance [data-fin-tab=payroll]'); pg.wait_for_timeout(500)
            ck('direktor: Joriy ish haqi o‘zgarmagan, shaxsiy oylik bloki yo‘q', {r[0]: r[1:] for r in pg.evaluate(PREV)} == P and pg.locator('[data-my-pay],[data-pay-cur]').count() == 0, pg.evaluate(PREV)); pg.context.close()

            pg = page(br, 'admin', 'AD', JAN); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(300); pg.click('#view-finance [data-fin-tab=payroll]'); pg.wait_for_timeout(500)
            c = pg.evaluate(CUR); t = pg.inner_text('#fin-body').replace('\xa0', ' ').replace(',', ' '); ck('admin, yanvar: 3 × 100 000, bonus 90 000, avans 100 000, qoldiq 290 000 (menejerdagidek)', c and c[0] == 300000 and '290 000' in t and '90 000' in t, (c, t[:700])); shot(pg, 'a_jan')
            pg.select_option('#fin-month', '2026-12'); pg.wait_for_timeout(400); c = pg.evaluate(CUR); ck('admin, yanvarda dekabrni tanlasa ham joriy hisob 0', c and c[0] == 0, c); pg.context.close()

            pg = page(br, 'manager', 'FM', JAN); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(300); pg.click('#view-finance [data-fin-tab=payroll]'); pg.wait_for_timeout(500)
            c = pg.evaluate(CUR); t = pg.evaluate("()=>[...document.querySelectorAll('#view-finance .fin-payroll-people article')].map(a=>a.textContent).find(a=>a.includes('Test Admin'))"); ck('menejer, yanvar: o‘z oyligi pog‘ona bo‘yicha', c and c[0] == 5000000, c)
            ck('menejer, yanvar: adminning qoldig‘i admin panelidagidek (290 000)', '290,000' in t or '290 000' in t.replace('\xa0', ' '), t[:300]); pg.context.close()

        if 'marketing' in PART:
            pg = page(br, 'marketing', 'DR', DEC, 1200); pg.evaluate("document.querySelectorAll('.view').forEach(v=>v.classList.toggle('active',v.id==='view-salary'));document.querySelector('#salary-month').dispatchEvent(new Event('change'))"); pg.wait_for_timeout(200)
            g = lambda: pg.evaluate("()=>Object.fromEntries([...document.querySelectorAll('#salary-breakdown article')].map(a=>[a.querySelector('span').textContent,Number(a.querySelector('strong').textContent.replace(/\\D/g,''))]))")
            ck('marketing, dekabr: tasdiqlangan oylik ikki filial yig‘indisi', g() == {'Tasdiqlangan oylik': 2500000, 'Bonus': 0, 'Jarima': 0, 'Avans': 0, 'To‘langan oylik': 0, 'Qolgan summa': 2500000}, g())
            pg.evaluate("()=>{const s=document.querySelector('#salary-month');s.value='2026-11';s.dispatchEvent(new Event('change'))}"); ck('marketing, tasdiqlanmagan oy: 0', set(g().values()) == {0} and 'yanvardan' in pg.evaluate("document.querySelector('#salary-note').textContent"), g()); pg.context.close()

            pg = page(br, 'marketing', 'DR', DEC, 1200, {k: {} for k in ('newActionPayrollDemoV1', 'newActionFinanceMockV1')}); pg.evaluate("['newActionPayrollDemoV1','newActionFinanceMockV1'].forEach(k=>localStorage.removeItem(k));document.querySelector('#salary-month').dispatchEvent(new Event('change'))")
            ck('marketing: ma’lumot bo‘lmasa namuna summa chiqmaydi', set(g().values()) == {0}, g()); pg.context.close()

    finally:
        br.close(); srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta FAIL: {fails}')
raise SystemExit(1 if fails else 0)
