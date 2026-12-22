"""To'lov taqsimoti testi (soxta ma'lumot). Ishga tushirish:  python3 tests/balance/alloc_test.py
Qoida (Dilmurod, 2026-12-21): to'lov avval kurs qarzini, so'ng qo'shimcha qarzdorliklarni yopadi, ortgani balansda turadi;
balansdagi ortiqcha pul keyingi birinchi qarzga yechiladi. director/manager/admin."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8799
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')
MONTH = TODAY[:7]
PID, EID = 'p-al-1', 'e-al-1'
REG = {'list': [
    {'id': 'FM-026', 'name': 'Test Menejer', 'role': 'Filial menejeri', 'position': 'Filial menejeri', 'phone': '+998 90 000 00 01', 'branch': '26-mikrorayon', 'pin': '9007', 'status': 'Faol', 'v': 1},
    {'id': 'A-026', 'name': 'Test Admin', 'role': 'Administrator', 'position': 'Administrator', 'phone': '+998 90 000 00 02', 'branch': '26-mikrorayon', 'pin': '9008', 'status': 'Faol', 'v': 1},
    {'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'position': 'Direktor', 'phone': '+998 90 000 00 03', 'branch': 'Markaz', 'pin': '9009', 'status': 'Faol', 'v': 1}], 'history': []}


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def seed(sid, course_due, stored, debts):
    first = TODAY[:8] + '01'
    sh = {'groups': [{'days': ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], 'name': 'A 214', 'room': '4-xona', 'time': '10:30', 'price': 350000,
                      'branch': '26-mikrorayon', 'course': 'Elementary', 'module': '9-modul', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': 'Miss Test',
                      'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': first}],
          'people': [{'id': PID, 'name': 'Test Oquvchi', 'phone': '+998 90 111 22 33', 'pin': '1234', 'directions': ['Ingliz tili']}],
          'enrollments': [{'id': EID, 'group': 'A 214', 'joined': first, 'points': 0, 'status': 'Faol', 'balance': stored, 'personId': PID, 'activatedAt': first, 'marks': {}}],
          'events': [], 'marketingShares': {}}
    ck_key = 'C|%s|A 214|%s' % (PID, MONTH)
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': sh,
         'newActionLedgerEditsV1': {ck_key: ({'del': True} if course_due == 0 else {'amount': course_due})},
         'newActionFinanceMockV1': {'payments': [], 'expenses': [], 'debts': debts},
         'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def debt(i, amount, created):
    return {'id': i, 'personId': PID, 'enrollmentId': EID, 'name': 'Test Oquvchi', 'group': 'A 214', 'service': 'KITOB', 'balance': -amount, 'expected': amount,
            'promise': TODAY, 'status': 'Bugun', 'branch': '26-mikrorayon', 'source': 'additional-service', 'createdAt': created}


def page(br, panel, sid, course_due, stored, debts):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid, course_due, stored, debts)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    if panel == 'director':
        pg.evaluate("()=>showDirectorView('groups')")
    else:
        pg.locator('a[data-manager-view=groups]').first.click()
    pg.wait_for_timeout(900)
    pg.locator('button.group-open[data-group="A 214"]').first.click(); pg.wait_for_timeout(900)
    pg.locator('[data-student-profile]').first.click(); pg.wait_for_timeout(900)
    return pg


def st(pg):
    return pg.evaluate("""()=>{const D=DirectorStore,e=D.enrollment('%s'),f=JSON.parse(localStorage.getItem('newActionFinanceMockV1'));
      return {stored:e.balance,bal:NA_ALLOC.bal(e),debts:(f.debts||[]).map(d=>({id:d.id,bal:d.balance,settled:!!d.settled,paid:d.paidSum||0,fc:d.fromCredit||0})),pays:f.payments}}""" % EID)


def pay(pg, amount, purpose='Kurs'):
    pg.locator('[data-profile-pay]:visible').first.click(); pg.wait_for_timeout(400)
    d = pg.locator('dialog[open]').last
    d.locator('select[name=purpose]').select_option(purpose)
    d.locator('input[name=amount]').fill(str(amount))
    d.locator('button[type=submit], .primary').last.click(); pg.wait_for_timeout(700)


def add_debt(pg, amount):
    pg.locator('[data-payment-menu]:visible').first.click(); pg.wait_for_timeout(200)
    pg.locator('[data-profile-debt]:visible').first.click(); pg.wait_for_timeout(400)
    d = pg.locator('dialog[open]').last
    d.locator('input[name=item]').fill('Forma')
    d.locator('input[name=amount]').fill(str(amount))
    d.locator('button[type=submit], .primary').last.click(); pg.wait_for_timeout(700)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            print('--- ' + panel)
            T0 = '2026-01-01T00:00:00Z'
            # A) kurs 350 000 + qo'shimcha 30 000; 370 000 to'landi -> kurs yopildi, qo'shimchadan 10 000 qoldi
            pg = page(br, panel, sid, 350000, -30000, [debt('d1', 30000, T0)])
            s0 = st(pg)
            ck(panel + ' A: boshlang‘ich balans −380 000', s0['bal'] == -380000, s0)
            pay(pg, 370000, 'Kurs')
            s1 = st(pg)
            ck(panel + ' A: 370 000 → balans −10 000', s1['bal'] == -10000, s1)
            ck(panel + ' A: qo‘shimcha qarzdan 10 000 qoldi', s1['debts'][0]['bal'] == -10000 and s1['debts'][0]['paid'] == 20000, s1['debts'])
            al = s1['pays'][-1].get('alloc') or {}
            ck(panel + ' A: taqsimot yozildi (kurs 350 000, qo‘shimcha 20 000)', al.get('course') == 350000 and sum(x['use'] for x in al.get('extra', [])) == 20000 and al.get('credit') == 0, al)
            row = pg.locator('.gp-alloc').first
            ck(panel + ' A: tarixda taqsimot ko‘rinadi', row.count() == 1 and 'kursga 350' in row.inner_text(), row.count())
            # A2) shu to'lovni Moliya orqali o'chirish -> qarz qayta ochiladi
            pid = s1['pays'][-1]['id']
            pg.evaluate("id=>{const b=document.querySelector(`[data-fin-record][data-id=\"${id}\"][data-action=delete]`);b.click()}", pid)
            pg.wait_for_timeout(500)
            pg.locator('dialog[open] button.primary').last.click(); pg.wait_for_timeout(700)
            s2 = st(pg)
            ck(panel + ' A2: to‘lov o‘chirildi → balans −380 000, qarz qayta 30 000', s2['bal'] == -380000 and s2['debts'][0]['bal'] == -30000 and not s2['debts'][0]['settled'], s2)
            ck(panel + ' A: JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
            # B) 400 000 (maqsad: qo'shimcha) -> kurs 350, qo'shimcha 30, balansda +20 000; yangi 50 000 qarz -> 20 000 balansdan
            pg = page(br, panel, sid, 350000, -30000, [debt('d1', 30000, T0)])
            pay(pg, 400000, 'Qo‘shimcha to‘lov')
            s1 = st(pg)
            ck(panel + ' B: 400 000 → balans +20 000, qo‘shimcha yopildi', s1['bal'] == 20000 and s1['debts'][0]['settled'], s1)
            add_debt(pg, 50000)
            s2 = st(pg)
            nd = [d for d in s2['debts'] if d['id'] != 'd1'][0]
            ck(panel + ' B: yangi 50 000 qarzga balansdagi 20 000 yechildi', nd['fc'] == 20000 and nd['bal'] == -30000 and s2['bal'] == -30000, s2)
            pg.wait_for_timeout(600)
            hist = pg.locator('.gp-profile-payments').first.inner_text().replace('\u00a0', ' ').replace(',', ' ')
            ck(panel + ' B: tarixda qarzdorlik asl summada (−50 000), qolgani emas', '50 000' in hist and '30 000 so' not in hist.split('Forma')[1][:60], hist[:500])
            ck(panel + ' B: JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
            # C) avval to'lov (qarz yo'q, kurs 0) -> balansda; keyin qarz -> balansdan yopiladi (Turemuratov holati)
            pg = page(br, panel, sid, 0, 0, [])
            pay(pg, 20000, 'Qo‘shimcha to‘lov')
            s1 = st(pg)
            ck(panel + ' C: qarzsiz 20 000 → balans +20 000', s1['bal'] == 20000, s1)
            add_debt(pg, 20000)
            s2 = st(pg)
            ck(panel + ' C: keyin kiritilgan 20 000 qarz balansdan yopildi, balans 0', s2['bal'] == 0 and s2['debts'][0]['settled'], s2)
            ck(panel + ' C: JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
            # D) to'lovda eski guruh nomi qolgan bo'lsa ham (enrollmentId bir xil) jadvalda «To'langan» ko'rinadi
            pg = page(br, panel, sid, 270000, 270000, [])
            r = pg.evaluate("""()=>{const e=DirectorStore.enrollment('%s'),d=NewActionStudentProfilePanels.demo(DirectorStore.person(e.personId),[{enrollment:e,group:DirectorStore.group(e.group)}],[],
              [{group:'ESKI',enrollmentId:e.id,amount:270000,purpose:'Kurs',kind:'payment',date:DirectorStore.today()},{group:'BOSHQA',enrollmentId:'x',amount:5000,purpose:'Kurs',kind:'payment',date:DirectorStore.today()}],DirectorStore.today());return d.sch.map(x=>x.paid)}""" % EID)
            ck(panel + ' D: eski guruh nomidagi to‘lov jadvalda ko‘rinadi', r == [270000], r)
            pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
