"""O'qituvchi/supporterga faqat O'Z tasdiqlangan oyligi (tools/sql/2026-12-teacher-pay.sql). Lokal Postgres + haqiqiy panellar; Supabase'ga ulanmaydi.
Ishga tushirish: python3 tests/db/teacher_pay_test.py
 1) migratsiyadan oldin o'qituvchi oylik kalitlarini olmaydi; 2) keyin faqat o'z qatorlari (boshqa xodim ismi/summasi, guruh tushumi, stavkalar, to'lovlar yo'q);
 3) yozish huquqi berilmaydi; 4) boshqa rollar o'zgarmaydi; 5) bir xil ism — faqat o'z filiali; 6) panelda ko'rinadi; 7) rollback aynan avvalgi holat."""
import json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'sync'))
from playwright.sync_api import sync_playwright
from fake_cloud import open_panel
from pg_cloud import start, PgCloud, DS
PORT, fails = int(os.environ.get('PORT_', 8893)), []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:900], flush=True)
    if not c: fails.append(n)


PAY, FIN, ADJ = 'newActionPayrollDemoV1', 'newActionFinanceMockV1', 'newActionPayAdjustV1'
B26, B21 = '26-mikrorayon', '21-mikrorayon'
st = lambda i, n, r, b, ph, s='Faol': {'id': i, 'name': n, 'role': r, 'position': r, 'phone': ph, 'branch': b, 'status': s, 'v': 1}
REG = {'history': [], 'list': [st('dddddddd', 'Dir', 'Direktor', 'Markaz', '+998907777777'), st('ffffffff', 'Mgr', 'Filial menejeri', B26, '+998906666666'), st('aaaaaaaa', 'Ali Teacher', 'O‘qituvchi', B26, '+998901111111'),
                               st('bbbbbbbb', 'Vali Teacher', 'O‘qituvchi', B21, '+998902222222'), st('cccccccc', 'Sup One', 'Supporter', B26, '+998903333333')]}
row = lambda n, r, a, rev=9000001: {'name': n, 'role': r, 'accrued': a, 'reward': 0, 'penalty': 0, 'advance': 0, 'studentsRevenue': rev, 'groups': []}
OTHERS = lambda b: [row('Vali Teacher', 'O‘qituvchi', 7770001), row('Mgr', 'Filial menejeri', 7770002), row('Sup One', 'Supporter', 1500000)] + [row('Ali Teacher', 'O‘qituvchi', 2000000 if b == B26 else 900000)]
AP = [{'month': '2026-12', 'branch': b, 'at': '2026-12-27T10:00:00Z', 'actor': 'Direktor', 'manual': True, 'note': 'Vali Teacher avansi 7770003', 'marketingShares': {'x': 7770004}, 'rows': OTHERS(b),
       'edits': [{'name': 'Vali Teacher', 'from': 1, 'to': 7770005}, {'name': 'Ali Teacher', 'from': 1, 'to': 2}]} for b in (B26, B21)] + [{'month': '2026-11', 'branch': B21, 'at': '2026-12-01T10:00:00Z', 'actor': 'Direktor', 'rows': [row('Vali Teacher', 'O‘qituvchi', 7770006)]}]
ex = lambda i, b, w, k, a: {'id': i, 'date': '2026-12-20', 'branch': b, 'category': 'Avans', 'payrollWorker': w, 'payrollMonth': '2026-12', 'payrollKind': k, 'amount': a}
ad = lambda i, b, w, k, a: {'id': i, 'branch': b, 'month': '2026-12', 'worker': w, 'kind': k, 'amount': a, 'reason': 'sabab-' + i, 'at': '2026-12-28T10:00:00Z'}
D = {DS: {'groups': [], 'people': [], 'enrollments': [], 'events': []}, 'newActionStaffRegistryV1': REG, 'newActionDemoOffV1': 1,
     PAY: {'staff': {'Ali Teacher': {'fixed': 1}, 'Vali Teacher': {'fixed': 7770007}}, 'managerRates': {B26: {'base': 7770008}}, 'salaryVisibility': {B26 + '|Ali Teacher': True, B21 + '|Vali Teacher': False}, 'approvals': AP},
     FIN: {'payments': [{'id': 'p', 'amount': 7770009, 'student': 'X'}], 'debts': [{'id': 'd', 'amount': 7770010}], 'payroll': [{'name': 'Vali Teacher', 'accrued': 7770011}],
           'expenses': [ex('e1', B26, 'Ali Teacher', 'advance', 300000), ex('e2', B21, 'Vali Teacher', 'advance', 7770012), {'id': 'e3', 'date': '2026-12-20', 'branch': B26, 'category': 'Ijara', 'amount': 7770013}, ex('e4', B26, 'Sup One', 'advance', 100000)]},
     ADJ: [ad('a1', B26, 'Ali Teacher', 'bonus', 50000), ad('a2', B21, 'Vali Teacher', 'fine', 7770014), ad('a3', B26, 'Sup One', 'bonus', 20000)]}
G = start('55471', D); psql, get, U = G['psql'], G['get'], G['U']
SQ = os.path.join(ROOT, 'tools', 'sql'); MIG, RB = os.path.join(SQ, '2026-12-teacher-pay.sql'), os.path.join(SQ, '2026-12-teacher-pay.rollback.sql')
FN = "select string_agg(p.oid::regprocedure::text||'='||md5(pg_get_functiondef(p.oid))||'='||coalesce(array(select unnest(p.proacl)::text order by 1)::text,'null'),E'\\n' order by p.oid::regprocedure::text) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('app_private','public') and p.prokind='f'"
PROD = {'state_view': '4a7f0786c3d56e5f4a9030c51994558b', 'state_acl_json': '3f4859aa21b9ee40fc56f85cd50d9d5c'}  # 2026-12-29 da production'dagi md5(prosrc)
md = lambda: {k: psql(f"select md5(p.prosrc) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='app_private' and p.proname='{k}'") for k in PROD}
VER = "select string_agg(key||':'||version||':'||md5(data::text),',' order by key) from app_private.app_state_store"
ROLES = ['dir', 'mgr', 'mk']
allv = lambda w: {k: get(w, k) for k in D if k != DS}
allk = lambda w: G['keys'](w)
CL = PgCloud(G, REG, {'dddddddd': 'dir', 'aaaaaaaa': 'teacher', 'cccccccc': 'sup'})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
MP = "()=>[...document.querySelectorAll('[data-my-pay]')].map(r=>[r.dataset.myPay,...['accrued','reward','penalty','advance','paid','left'].map(k=>Number(r.querySelector(`[data-mp=${k}]`).textContent.replace(/\\D/g,'')))])"


def panel(br, sid, role):
    p = open_panel(br, CL, PORT, role, sid, role, B26, extra={'newActionCloudUserV1': {'name': sid, 'role': role, 'phone': next(x['phone'] for x in REG['list'] if x['id'] == sid)}}, size={'width': 390, 'height': 844})
    p.wait_for_selector('.bottom-nav button:visible, nav button:visible', timeout=9000); p.wait_for_timeout(500)
    if p.locator('button[data-view=salary]:visible').count(): p.locator('button[data-view=salary]:visible').first.click()
    else: p.click('button[data-view=more]'); p.wait_for_timeout(300); p.locator('button:visible', has_text='Oylik').first.click()
    p.wait_for_timeout(400); p.click('[data-tab="salary:ap"]'); p.wait_for_timeout(500); return p


try:
    print('--- Oldin'); base, ver0 = psql(FN), psql(VER)
    ck('sinov bazasi = production funksiyalari (md5)', md() == PROD, md())
    ck('oldin: o‘qituvchi oylik kalitlarini umuman olmaydi (muammo takrorlanadi)', get('teacher', PAY) is None and get('teacher', FIN) is None and get('teacher', ADJ) is None)
    was = {w: allv(w) for w in ROLES}; wask = {w: allk(w) for w in ROLES + ['teacher']}
    print('--- Migratsiya'); psql(f=MIG)
    p, f, a = get('teacher', PAY), get('teacher', FIN), get('teacher', ADJ)
    ck('o‘qituvchi: ikkala filialdagi o‘z qatorlari, boshqa oy/xodim yo‘q', [(x['month'], x['branch'], [r['name'] for r in x['rows']], x['rows'][0]['accrued']) for x in p['approvals']] == [('2026-12', B26, ['Ali Teacher'], 2000000), ('2026-12', B21, ['Ali Teacher'], 900000)], p)
    ck('o‘qituvchi: o‘z avansi va bonusi', [x['id'] for x in f['expenses']] == ['e1'] and [x['id'] for x in a] == ['a1'] and p['salaryVisibility'] == {B26 + '|Ali Teacher': True}, [f, a, p['salaryVisibility']])
    s = get('sup', PAY), get('sup', FIN), get('sup', ADJ)
    ck('supporter: faqat o‘z qatorlari', [r['name'] for x in s[0]['approvals'] for r in x['rows']] == ['Sup One'] * 2 and [x['id'] for x in s[1]['expenses']] == ['e4'] and [x['id'] for x in s[2]] == ['a3'], s)
    for n, v in (('o‘qituvchi', (p, f, a)), ('supporter', s)):
        t = json.dumps(v, ensure_ascii=False); ck(n + ': birorta begona ism, summa, guruh tushumi, stavka yo‘q', '777' not in t and '9000001' not in t and 'Vali' not in t and 'Mgr' not in t and 'studentsRevenue' not in t and 'staff' not in v[0] and v[1]['payments'] == [] and v[1]['debts'] == [], t)
    ck('o‘qituvchiga aynan 3 ta kalit qo‘shildi', allk('teacher') - wask['teacher'] == {PAY, FIN, ADJ} and wask['teacher'] <= allk('teacher'), allk('teacher') ^ wask['teacher'])
    ck('boshqa o‘qituvchi o‘zinikini ko‘radi (Ali yo‘q)', 'Ali' not in json.dumps(get('t2', PAY), ensure_ascii=False) and len(get('t2', PAY)['approvals']) == 3, get('t2', PAY))
    for k in (PAY, FIN, ADJ): ck('o‘qituvchi yoza olmaydi: ' + k, not G['put']('teacher', k, {'x': 1})[0] and not G['put']('sup', k, {'x': 1})[0])
    ck('direktor, menejer, mobilograf: hech narsa o‘zgarmadi', all(allv(w) == was[w] and allk(w) == wask[w] for w in ROLES), [w for w in ROLES if allv(w) != was[w] or allk(w) != wask[w]])
    ck('funksiyani brauzerdan to‘g‘ridan-to‘g‘ri chaqirib bo‘lmaydi', psql(G['sess']('teacher') + f"select app_private.st_rs_pay_view('{PAY}','{{}}'::jsonb,'Vali Teacher','bbbbbbbb')", check=False)[0] != 0)
    ck('ma’lumot o‘zgarmadi (versiya va mazmun)', psql(VER) == ver0)
    print('--- Bir xil ism'); tw = json.loads(json.dumps(REG)); tw['list'].append(st('eeeeeeee', 'Ali Teacher', 'O‘qituvchi', B21, '+998905550000'))
    psql(f"update app_private.app_state_store set data={G['q'](tw)} where key='newActionStaffRegistryV1'")
    ck('shu ismli boshqa faol xodim bo‘lsa — faqat o‘z filiali', [x['branch'] for x in get('teacher', PAY)['approvals']] == [B26], get('teacher', PAY))
    tw['list'][-1]['status'] = 'O‘chirilgan'; psql(f"update app_private.app_state_store set data={G['q'](tw)} where key='newActionStaffRegistryV1'")
    ck('o‘chirilgan adash hisobga olinmaydi', len(get('teacher', PAY)['approvals']) == 2)
    psql(f"update app_private.app_state_store set data={G['q'](REG)} where key='newActionStaffRegistryV1'")
    print('--- Panellar (haqiqiy SQL bilan)')
    with sync_playwright() as pw:
        br = pw.chromium.launch(); q = panel(br, 'aaaaaaaa', 'teacher'); r = q.evaluate(MP)
        ck('o‘qituvchi paneli: 2 filial, bonus/avans/qoldiq to‘g‘ri', r == [['2026-12|' + B26, 2000000, 50000, 0, 300000, 0, 1750000], ['2026-12|' + B21, 900000, 0, 0, 0, 0, 900000]], r)
        ck('o‘qituvchi paneli: saqlash xatosi va JS xato yo‘q', q.errs == [] and q.evaluate("NASync.status()") == 'saved', [q.errs, q.evaluate("NASync.status()")]); q.context.close()
        q = panel(br, 'cccccccc', 'supporter'); r = q.evaluate(MP)
        ck('supporter paneli: 2 tasdiq, bonus/avans/qoldiq to‘g‘ri', r == [['2026-12|' + B26, 1500000, 20000, 0, 100000, 0, 1420000], ['2026-12|' + B21, 1500000, 0, 0, 0, 0, 1500000]], r)
        ck('supporter paneli: JS xato yo‘q', q.errs == [], q.errs); q.context.close()
        print('--- Rollback'); psql(f=RB); ck('rollback: hamma funksiya va ruxsatlar aynan avvalgidek', psql(FN) == base and md() == PROD, [x for x in psql(FN).split('\n') if x not in base.split('\n')])
        ck('rollback: o‘qituvchi yana olmaydi', get('teacher', PAY) is None)
        q = panel(br, 'aaaaaaaa', 'teacher'); ck('bazadagi ruxsatsiz ham panel ishlaydi («Hali tasdiqlangan oylik yo‘q»)', 'Hali tasdiqlangan oylik yo‘q' in q.inner_text('body') and q.errs == [], [q.inner_text('body')[:400], q.errs]); br.close()
    psql(f=MIG); a1 = psql(FN); psql(f=MIG); ck('migratsiyani ikki marta qo‘yish xavfsiz', psql(FN) == a1)
finally:
    srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta FAIL: {fails}'); sys.exit(1 if fails else 0)
