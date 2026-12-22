"""O'quvchi panelidagi «Mening balansim» admin/menejer/direktor kartasidagi balans bilan bir xilmi (soxta ma'lumot).
Ishga tushirish:  python3 tests/balance/ledger_parity_test.py
Panel o'quvchilar uchun newActionStudentLedgerV1 ni yozadi; undagi balans kartadagi «Joriy balans» bilan teng bo'lishi kerak
(saqlangan balans + to'lov jadvali farqi, to'lov va «Qo'shimcha qarzdorlik» bilan)."""
import json, os, re, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8798
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')
FIRST = TODAY[:8] + '01'
PID, EID = 'p-test-1', 'e-test-1'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


REG = {'list': [
    {'id': 'FM-026', 'name': 'Test Menejer', 'role': 'Filial menejeri', 'phone': '+998 90 000 00 01', 'branch': '26-mikrorayon', 'pin': '9007', 'status': 'Faol', 'v': 1},
    {'id': 'A-026', 'name': 'Test Admin', 'role': 'Administrator', 'phone': '+998 90 000 00 02', 'branch': '26-mikrorayon', 'pin': '9008', 'status': 'Faol', 'v': 1},
    {'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'phone': '+998 90 000 00 03', 'branch': 'Markaz', 'pin': '9009', 'status': 'Faol', 'v': 1}], 'history': []}

CASES = [
    ('saqlangan −480 000, jadval yo‘q', -480000, {'C|%s|A 214|%s' % (PID, TODAY[:7]): {'del': True}}, [], []),
    ('oy hisoblangan, to‘lov yo‘q', 0, {}, [], []),
    ('oy hisoblangan, 200 000 to‘langan', 0, {}, [{'id': 'pay1', 'personId': PID, 'group': 'A 214', 'date': FIRST, 'amount': 200000, 'method': 'Naqd', 'purpose': 'Kurs to‘lovi', 'kind': 'course', 'createdAt': FIRST + 'T10:00:00'}], []),
    ('qo‘shimcha qarzdorlik −50 000', -50000, {'C|%s|A 214|%s' % (PID, TODAY[:7]): {'del': True}}, [],
     [{'id': 'd1', 'personId': PID, 'enrollmentId': EID, 'name': 'Test Oquvchi', 'group': 'A 214', 'balance': -50000, 'expected': 50000, 'createdAt': FIRST + 'T09:00:00', 'branch': '26-mikrorayon'}]),
]


def seed(sid, stored, edits, pays, debts):
    shared = {'groups': [{'days': ['tue', 'thu', 'sat'], 'name': 'A 214', 'part': 'a/b', 'room': '4-xona', 'time': '10:30', 'exams': [], 'price': 480000,
                          'branch': '26-mikrorayon', 'course': 'Elementary', 'module': '9-modul', 'skills': {}, 'status': 'Faol', 'endDate': '2027-10-06',
                          'teacher': 'Miss Test', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': FIRST}],
              'people': [{'id': PID, 'name': 'Test Oquvchi', 'phone': '+998 90 111 22 33', 'directions': ['Ingliz tili']}],
              'enrollments': [{'id': EID, 'group': 'A 214', 'joined': FIRST, 'status': 'Faol', 'balance': stored, 'personId': PID, 'activatedAt': FIRST, 'marks': {}}],
              'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': shared, 'newActionLedgerEditsV1': edits,
            'newActionFinanceMockV1': {'payments': pays, 'expenses': [], 'debts': debts}, 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def num(txt):
    m = re.search(r'([−-]?)\s*([\d\s ,.]+)', txt)
    if not m:
        return None
    v = int(re.sub(r'\D', '', m.group(2)) or 0)
    return -v if m.group(1) else v


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            for title, stored, edits, pays, debts in CASES:
                ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
                pg = ctx.new_page()
                errs = []
                pg.on('pageerror', lambda e: errs.append(str(e)))
                pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
                pg.add_init_script(init_js(seed(sid, stored, edits, pays, debts)))
                pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
                pg.wait_for_timeout(2500)
                if panel == 'director':
                    pg.evaluate("()=>showDirectorView('groups')")
                else:
                    pg.locator('a[data-manager-view=groups]').first.click()
                pg.wait_for_timeout(800)
                pg.locator('button.group-open[data-group="A 214"]').first.click()
                pg.wait_for_timeout(900)
                pg.locator('[data-student-profile]').first.click()
                pg.wait_for_timeout(1800)
                if not pg.locator('.sx2-bal').count():
                    print('DEBUG', pg.evaluate("()=>[...document.querySelectorAll('[class*=balance],[class*=bal]')].slice(0,8).map(e=>e.className+' :: '+e.innerText.slice(0,60))"))
                    raise SystemExit(2)
                card = num(pg.locator('.sx2-bal').first.inner_text())
                led = pg.evaluate("(p)=>{const l=JSON.parse(localStorage.getItem('newActionStudentLedgerV1')||'null');return l&&l.by&&l.by[p]?l.by[p].balance:null}", PID)
                ck(f'{panel} · {title}: karta {card} = o‘quvchi balansi {led}', card is not None and led is not None and card == led, (card, led))
                ck(f'{panel} · {title}: JS xato yo‘q', not errs, errs)
                ctx.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
