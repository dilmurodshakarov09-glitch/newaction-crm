"""FIX oylik «Kategoriyalar va Roadmap»da (Dilmurod, 2026-12-28): Supporter/Admin/Marketing toifasi va shaxsiy summa → Joriy ish haqi; menejer faqat ko'radi;
supporter paneli FIXni roadmapdagi o'z yozuvidan oladi. Soxta ma'lumot.   python3 tests/staff/roadmap_fix_test.py   (SHOTS=papka)"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PORT = 8834; SHOT = os.environ.get('SHOTS')
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
fails = []
def ck(n, c, e=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(e)[:900]); c or fails.append(n)
st = lambda i, n, r, ph, b, pos=None: {'id': i, 'name': n, 'role': r, 'position': pos or r, 'phone': ph, 'branch': b, 'pin': '9009', 'status': 'Faol', 'v': 1}
L = [st('DR', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz'), st('FM', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '21-mikrorayon'), st('AD', 'Test Admin', 'Administrator', '+998 90 000 00 02', '21-mikrorayon'),
     st('SU', 'Test Supporter', 'Supporter', '+998 90 000 00 04', '21-mikrorayon'), st('S2', 'Ikki Supporter', 'Supporter', '+998 90 000 00 05', '21-mikrorayon'), st('MB', 'Test Mobil', 'Marketing xodimi', '+998 90 000 00 06', 'Markaz', 'Mobilograf')]
BASE = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': {'list': L, 'history': []}, 'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
        'newActionAttendanceV2': {'records': {'SU|2026-12-01': {'in1': '08:50'}, 'SU|2026-12-02': {'in1': '08:50'}}, 'schedules': {'SU': {'days': [1, 2, 3, 4, 5]}}, 'history': []},
        'newActionEmployeeRoadmapDemoV1': {'rm2Seeded': 1, 'tasks': [], 'teacher': [{'grade': 'A', 'rate': 30}], 'supporter': [{'grade': 'A', 'rate': 1500000}, {'grade': 'B', 'rate': 2000000}, {'grade': 'C', 'rate': 3000000}], 'assignments': {}},
        'newActionDirectorSettingsDemoV1': {'rooms': [], 'courses': [], 'holidays': [{'date': '2026-12-30', 'name': 'Test'}, {'date': '2026-12-31', 'name': 'Yangi yil'}]},
        'newActionPayrollDemoV1': {'approvals': [], 'salaryVisibility': {'x': 1}}}
def page(br, panel, sid, extra=None):
    d = dict(BASE, **(extra or {}), newActionAuthSessionV1={'staffId': sid, 'v': 1, 'at': 1}); pg = br.new_context(viewport={'width': 1400, 'height': 900}).new_page(); pg.errs = []
    pg.clock.install(time='2026-12-28T12:00:00+05:00'); pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script("(()=>{const s=%s;if(!sessionStorage.__s){for(const k in s)localStorage.setItem(k,typeof s[k]=='string'?s[k]:JSON.stringify(s[k]));sessionStorage.__s=1}sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));sessionStorage.setItem('naSupporterSession','SU')})()" % json.dumps(d))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html'); pg.wait_for_timeout(2400); return pg
LS = lambda pg, k: pg.evaluate("k=>JSON.parse(localStorage.getItem(k)||'null')", k); V = '#view-employeeRoadmap '
def shot(pg, n): SHOT and pg.screenshot(path=f'{SHOT}/{n}.png')
def fix(pg, n, g, own=None):
    pg.click(f'{V}[data-rmcat="{n}"]'); pg.select_option('.sx2-dialog [name=g]', g)
    if own is not None: pg.fill('.sx2-dialog [name=fix]', own)
    ck(n + ': oynada reja kunlari so‘ralmaydi', pg.locator('.sx2-dialog [name=days]').count() == 0)
    pg.click('.sx2-dialog button.primary'); pg.wait_for_timeout(200)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        pg = page(br, 'director', 'DR'); pg.evaluate("showDirectorView('employeeRoadmap')"); pg.wait_for_timeout(300)
        ck('4 ta bo‘lim', pg.locator(V + '#rm-role button').all_inner_texts() == ['O‘qituvchilar', 'Supporterlar', 'Adminlar', 'Marketing xodimlari'])
        pg.click(V + '[data-r=supporter]'); fix(pg, 'Test Supporter', 'B'); p = LS(pg, 'newActionPayrollDemoV1')
        ck('supporter toifa B → FIX 2 000 000', p['staff'] == {'Test Supporter': {'fixed': 2000000}} and p['salaryVisibility'] == {'x': 1}, p); ck('kartada ko‘rinadi', 'B toifa bo‘yicha' in pg.inner_text(V + '[data-rmcard="Test Supporter"]'), pg.inner_text(V + '[data-rmcard="Test Supporter"]')); shot(pg, 'rm_sup')
        fix(pg, 'Ikki Supporter', 'B', '2300000'); ck('shaxsiy summa ustun', LS(pg, 'newActionPayrollDemoV1')['staff']['Ikki Supporter']['fixed'] == 2300000)
        pg.click(V + '[data-rmtab=grades]'); pg.fill(V + '[data-rate="1"]', '2200000'); ck('summa probel bilan', pg.input_value(V + '[data-rate="1"]') == '2 200 000'); pg.click(V + '[data-save-rates]'); pg.wait_for_timeout(200); s = LS(pg, 'newActionPayrollDemoV1')['staff']
        ck('toifa summasi o‘zgarsa FIX yangilanadi, shaxsiysi emas', s['Test Supporter']['fixed'] == 2200000 and s['Ikki Supporter']['fixed'] == 2300000, s); shot(pg, 'rm_grades')
        pg.click(V + '[data-rmtab=path]'); pg.click(V + '[data-r=admin]'); fix(pg, 'Test Admin', 'A'); ck('summasiz toifa rad etiladi', 'summasi kiritilmagan' in pg.inner_text('.sx2-dialog .sx2-err')); pg.click('.sx2-dialog [data-x] >> nth=0')
        pg.click(V + '[data-rmtab=grades]'); pg.fill(V + '[data-rate="0"]', '2500000'); pg.click(V + '[data-save-rates]'); pg.click(V + '[data-rmtab=path]'); fix(pg, 'Test Admin', 'A'); ck('admin toifa A', LS(pg, 'newActionPayrollDemoV1')['staff']['Test Admin'] == {'fixed': 2500000}, LS(pg, 'newActionPayrollDemoV1')); shot(pg, 'rm_admin')
        ck('adminda ingliz tili bosqichlari yo‘q', pg.locator(V + '.rm-ladder').count() == 0)
        pg.click(V + '[data-r=marketing]'); ck('marketing: 4 lavozim, xodim ismi bilan', pg.locator(V + '.rm-card').count() == 4 and 'Test Mobil' in pg.inner_text(V + '[data-rmcard="Mobilograf"]')); fix(pg, 'Mobilograf', '', '1800000'); ck('mobilograf FIX', LS(pg, 'newActionPayrollDemoV1')['staff']['Mobilograf'] == {'fixed': 1800000}); shot(pg, 'rm_mk')
        a = LS(pg, 'newActionEmployeeRoadmapDemoV1'); ck('admin tarifi umumiy ro‘yxatda emas (o‘qituvchi/supporterga ko‘rinmaydi)', 'admin' not in a and a['assignments']['rates|admin']['list'][0]['rate'] == 2500000)
        pg.click(V + '[data-r=teacher]'); pg.click(V + '[data-rmtab=grades]'); ck('o‘qituvchi toifasi foizda', '%' in pg.inner_text(V + '.rm-rates'))
        pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(300); pg.select_option('#fin-branch', '21-mikrorayon'); pg.click('[data-fin-tab=payroll]'); pg.wait_for_timeout(400); b = '#view-finance '
        ck('Joriy ish haqida FIX kataklari yo‘q', pg.locator(b + '[data-field=fixed],' + b + '[data-marketing],' + b + '#fp-save-marketing').count() == 0)
        t = pg.evaluate("()=>[...document.querySelectorAll('#view-finance .fin-payroll-people article')].map(x=>x.textContent).find(x=>x.includes('Test Supporter'))"); ck('supporter: ish kunlari o‘zi (Du–Ju − 2 bayram = 21), 2 kun ishlagan', '/ 21 ish kuni × 2 ishlangan' in t and '2,200,000' in t.replace('\xa0', ','), t[:300])
        ck('marketing jadvali', '1' in pg.inner_text('[data-mk-fix]') and 'Belgilanmagan' in pg.inner_text('[data-mk-fix]')); shot(pg, 'pay')
        pg.evaluate("document.querySelectorAll('#view-finance details').forEach(x=>x.open=true)"); pg.locator('[data-open-roadmap=admin]:visible').first.click(); pg.wait_for_timeout(300); ck('tugma Roadmap «Adminlar»ni ochadi', pg.inner_text(V + '#rm-role .on') == 'Adminlar'); ck('direktor: JS xato yo‘q', not pg.errs, pg.errs)
        X = {k: LS(pg, k) for k in ('newActionEmployeeRoadmapDemoV1', 'newActionPayrollDemoV1')}; pg.context.close()
        pg = page(br, 'manager', 'FM', X); pg.evaluate("showDirectorView('employeeRoadmap')"); pg.click(V + '[data-r=admin]'); pg.wait_for_timeout(200); ck('21 menejer: ko‘radi, o‘zgartira olmaydi', 'A toifa' in pg.inner_text(V + '[data-rmcard="Test Admin"]') and pg.locator(V + '[data-rmcat]').count() == 0)
        pg.click(V + '[data-r=marketing]'); pg.wait_for_timeout(200); ck('21 menejer: marketing FIXi faqat ko‘rinadi (2027-01-02)', 'Test Mobil' in pg.inner_text(V + '[data-rmcard="Mobilograf"]') and '1,800,000' in pg.inner_text(V + '[data-rmcard="Mobilograf"]').replace(' ', ',').replace('\u00a0', ',') and pg.locator(V + '[data-rmcat]').count() == 0, pg.inner_text(V + '[data-rmcard="Mobilograf"]'))
        L26 = [dict(x, branch='26-mikrorayon') if x['id'] == 'FM' else x for x in L]; p2 = page(br, 'manager', 'FM', dict(X, newActionStaffRegistryV1={'list': L26, 'history': []})); p2.evaluate("showDirectorView('employeeRoadmap')"); ck('26 menejer: marketing yo‘q', p2.locator(V + '#rm-role button').count() == 3 and p2.locator(V + '[data-r=marketing]').count() == 0)
        pg.evaluate("showDirectorView('finance')"); pg.click('[data-fin-tab=payroll]'); pg.wait_for_timeout(400); t = pg.inner_text('#view-finance'); ck('menejer: FIX kataklari va namuna tarif yo‘q', pg.locator('#view-finance [data-field=fixed],#view-finance [data-open-roadmap]').count() == 0 and '4,000,000' not in t and '4 000 000' not in t and 'yanvardan hisoblanadi' in t, t[:800]); ck('menejer: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        pg = page(br, 'admin', 'AD', X); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(200)
        if pg.locator('[data-fin-tab=payroll]:visible').count(): pg.click('[data-fin-tab=payroll]'); pg.wait_for_timeout(400); t = pg.inner_text('#view-finance'); ck('admin: o‘z oyligi, 25 ish kuni', '0/25' in t, t[-900:])
        ck('admin: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        R = dict(X['newActionEmployeeRoadmapDemoV1']); R['assignments'] = {'supporter|Test Supporter': R['assignments']['supporter|Test Supporter']}
        pg = page(br, 'supporter', 'SU', {'newActionEmployeeRoadmapDemoV1': R, 'newActionPayrollDemoV1': {'approvals': []}}); r = pg.evaluate("()=>{const p=SupLib.payroll('SU','2026-12');return [p.fixed,p.days,p.worked,p.earned,SupLib.roadmap('Test Supporter').cat]}")
        ck('supporter paneli (server `staff` bermasa ham): FIX, kunlar, toifa', r == [2200000, 21, 2, 210000, 'B'] and pg.evaluate("[NA_WORKDAYS('SU','2027-02').length,NA_WORKDAYS('S2','2027-02').length]") == [20, 24], r); ck('supporter: JS xato yo‘q', not pg.errs, pg.errs)
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
