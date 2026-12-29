"""Tasdiqlangan oylikka keyin yozilgan bonus/jarima (pay-adjust.js, NAAdjLate): Oylik moliya, qoldiq, o'qituvchi paneli;
tasdiqdan oldin yozilgani (qatorda bor) ikki marta hisoblanmaydi. Soxta ma'lumot. python3 tests/balance/pay_adjust_test.py"""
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
PM = (TK.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')
adj = lambda i, w, k, n, m, at, r='O‘qituvchi': {'id': i, 'worker': w, 'kind': k, 'amount': n, 'month': m, 'at': at, 'date': at[:10], 'branch': '21-mikrorayon', 'reason': 'sabab ' + i, 'by': 'Filial menejeri', 'role': r}
row = lambda n, r, a, p=0, rv=0: {'name': n, 'role': r, 'accrued': a, 'reward': 0, 'penalty': p, 'advance': 0, 'studentsRevenue': rv, 'groups': [], 'detail': 'x'}
def data(sid):
    s = seed(sid)
    s['newActionPayrollDemoV1'] = {'approvals': [
        {'branch': '21-mikrorayon', 'month': PM, 'at': PM + '-28T13:00:00.000Z', 'actor': 'Direktor', 'rows': [row('Test Ustoz', 'O‘qituvchi', 1000000, 100000, 3000000)]},
        {'branch': '21-mikrorayon', 'month': CM, 'at': TODAY + 'T01:00:00.000Z', 'manual': True, 'actor': 'Direktor', 'rows': [row('Test Ustoz', 'O‘qituvchi', 2850000, 0, 9565000), row('Test Menejer', 'Filial menejeri', 8000000)]}]}
    s['newActionPayAdjustV1'] = [
        adj('eski', 'Test Ustoz', 'fine', 100000, PM, PM + '-20T10:00:00.000Z'),      # qatorda bor — qayta ayrilmasin
        adj('kech', 'Test Ustoz', 'bonus', 30000, PM, PM + '-28T15:00:00.000Z'),      # tasdiqdan keyin — qo'shilsin
        adj('jarima', 'Test Ustoz', 'fine', 50000, CM, TODAY + 'T00:30:00.000Z'),     # qo'lda kiritilgan oy — oldin yozilgani ham
        adj('mgr', 'Filial menejeri', 'bonus', 200000, CM, TODAY + 'T02:00:00.000Z', 'Filial menejeri')]
    s['newActionFinanceMockV1'] = {'payments': [], 'debts': [], 'payroll': [], 'expenses': [{'id': 'a1', 'payrollWorker': 'Test Ustoz', 'payrollKind': 'advance', 'payrollMonth': CM, 'date': TODAY, 'branch': '21-mikrorayon', 'amount': 450000, 'name': 'avans', 'category': 'Avans', 'recipient': 'Test Ustoz', 'method': 'Naqd', 'staff': 'x', 'reason': ''}]}
    return s
dg = lambda x: ''.join(c for c in x if c.isdigit())
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = newpage(br, data(sid), panel + '.html')
            pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(700)
            if panel == 'director': pg.select_option('#fin-branch', '21-mikrorayon'); pg.wait_for_timeout(400)
            pg.click('#view-finance [data-fin-tab="monthly"]'); pg.wait_for_timeout(500)
            pg.select_option('[data-approved-month]', NM); pg.wait_for_timeout(500)
            R = {(r['name'], r['month']): r for r in pg.evaluate('DirectorMonthlyRows')}
            a, b, m = R[('Test Ustoz', CM)], R[('Test Ustoz', PM)], R[('Test Menejer', CM)]
            ck(panel + ': joriy oy jarimasi', a['penalty'] == 50000 and a['reward'] == 0, a)
            ck(panel + ': tasdiqdan oldingisi ikki marta emas, keyingisi qo‘shildi', b['penalty'] == 100000 and b['reward'] == 30000, b)
            ck(panel + ': filial menejeri bonusi', m['reward'] == 200000, m)
            tr = pg.locator('#approved-monthly tr', has_text='Test Ustoz').filter(has_not_text='hali yopilmagan').first
            ck(panel + ': qoldiq 2 350 000', '2350000' in dg(tr.inner_text()), tr.inner_text())
            ck(panel + ': «To‘lanadigan summa» ustuni', dg(tr.locator('[data-due]').inner_text()) == '2350000' and 'to‘lanadigan summa' in pg.inner_text('#approved-monthly').lower(), tr.inner_text())
            ck(panel + ': boshqa xodimda ham', dg(pg.locator('#approved-monthly tr', has_text='Test Menejer').locator('[data-due]').inner_text()) == '8200000')
            ck(panel + ': tepada «Qolgan summa» = hamma to‘lanadigan', dg(pg.inner_text('#approved-monthly [data-fm="due"] strong')) == '11480000', pg.inner_text('#approved-monthly .fin-metrics'))
            H = pg.evaluate("[...document.querySelectorAll('#approved-monthly table')].slice(0,2).map(t=>[...t.rows].map(r=>[...r.cells].reduce((n,c)=>n+c.colSpan,0)))")
            ck(panel + ': qatorlar ustunlari teng', all(len(set(x)) == 1 for x in H), H)
            if os.environ.get('SHOTS'): pg.screenshot(path=f"{os.environ['SHOTS']}/due_{panel}.png", full_page=True)
            tr.locator('[data-worker]').first.click(); pg.wait_for_timeout(300)
            tx = pg.inner_text('dialog[open]')
            ck(panel + ': «Batafsil»da jarima va sababi', (panel == 'admin' or 'sabab jarima' in tx) and '50000' in dg(tx) and '2350000' in dg(tx), tx[:500])
            pg.click('dialog[open] [data-close]')
            pg.click('[data-approved-period="year"]'); pg.wait_for_timeout(400)
            ck(panel + ': o‘quv yili ham', any(r['penalty'] == 150000 and r['reward'] == 30000 for r in pg.evaluate('DirectorMonthlyRows') if r['name'] == 'Test Ustoz'), pg.evaluate('DirectorMonthlyRows'))
            ck(panel + ': avans tekshiruvi qoldig‘i', pg.evaluate("m=>NA_ADV.openPrev('21-mikrorayon',m,'Test Ustoz')[0].remaining", CM) == 930000)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        sd = data(None); sd['newActionStaffSessionV1'] = sd.get('newActionStaffSessionV1', {})
        pg = newpage(br, sd, 'teacher.html', 390)
        r = pg.evaluate("""m=>{const a=JSON.parse(localStorage.newActionPayrollDemoV1).approvals.find(x=>x.month===m);const x=NAAdjLate.row(a,a.rows[0]);return [x.reward,x.penalty,a.rows[0].reward]}""", PM)
        ck('teacher.html: yordamchi ulangan, asl qator o‘zgarmaydi', r == [30000, 100000, 0], r)
        if pg.locator('input[name=phone]').first.is_visible():
            pg.fill('input[name=phone]', '90 706 24 21'); pg.fill('input[name=pin]', '1110')
            pg.locator('button:visible:has-text("Kirish")').first.click(); pg.wait_for_timeout(2500)
        pg.locator('button[data-view=more]').click(); pg.wait_for_timeout(400)
        pg.locator('button:visible', has_text='Oylik').first.click(); pg.wait_for_timeout(500)
        pg.click('[data-tab="salary:ap"]'); pg.wait_for_timeout(500)
        pg.select_option('#ap-month', PM); pg.wait_for_timeout(400)
        t = pg.inner_text('body')
        ck('ustoz panelida tasdiqlangan oylik: bonus 30 000, qoldiq 930 000', '930000' in dg(t) and '30000' in dg(t), t[:900])
        ck('teacher.html: JS xato yo‘q', not pg.errs, pg.errs)
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
