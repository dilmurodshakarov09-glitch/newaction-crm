"""Balans mosligi testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/balance/balance_fix_test.py
Tekshiriladi (menejer, admin, direktor HTML): jadvalda qarz yo'q, lekin saqlangan balans manfiy bo'lsa kartada ogohlantirish;
«Balansni tuzatish» (sabab majburiy, hodisa yoziladi, jadval o'zgarmaydi); «Qo'shimcha qarzdorlik» bilan bog'langan balansda ogohlantirish yo'q;
Qarzdorlar ro'yxatida belgi; qayta muzlatishda previousStatus yo'qolmasligi."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8784
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')
MONTH = TODAY[:7]
PID, EID = 'p-test-1', 'e-test-1'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


REG = {'list': [
    {'id': 'FM-026', 'name': 'Test Menejer', 'role': 'Filial menejeri', 'position': 'Filial menejeri', 'phone': '+998 90 000 00 01', 'branch': '26-mikrorayon', 'pin': '9007', 'status': 'Faol', 'v': 1},
    {'id': 'A-026', 'name': 'Test Admin', 'role': 'Administrator', 'position': 'Administrator', 'phone': '+998 90 000 00 02', 'branch': '26-mikrorayon', 'pin': '9008', 'status': 'Faol', 'v': 1},
    {'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'position': 'Direktor', 'phone': '+998 90 000 00 03', 'branch': 'Markaz', 'pin': '9009', 'status': 'Faol', 'v': 1}], 'history': []}


def seed(sid, stored, del_charge, debts):
    first = TODAY[:8] + '01'
    shared = {'groups': [{'days': ['tue', 'thu', 'sat'], 'name': 'A 214', 'part': 'a/b', 'room': '4-xona', 'time': '10:30', 'exams': [], 'price': 480000,
                          'branch': '26-mikrorayon', 'course': 'Elementary', 'module': '9-modul', 'skills': {'9': ['Grammar']}, 'status': 'Faol',
                          'endDate': '2027-10-06', 'teacher': 'Miss Test', 'capacity': 12, 'duration': 90, 'students': 0, 'direction': 'Ingliz tili', 'startDate': first}],
              'people': [{'id': PID, 'name': 'Test Oquvchi', 'phone': '+998 90 111 22 33', 'pin': '1234', 'note': '', 'source': 'x', 'directions': ['Ingliz tili']}],
              'enrollments': [{'id': EID, 'group': 'A 214', 'joined': first, 'points': 0, 'status': 'Faol', 'balance': stored, 'personId': PID, 'activatedAt': first, 'marks': {}}],
              'events': [], 'marketingShares': {}}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': shared,
         'newActionLedgerEditsV1': ({'C|%s|A 214|%s' % (PID, MONTH): {'del': True}} if del_charge else {}),
         'newActionFinanceMockV1': {'payments': [], 'expenses': [], 'debts': debts}}
    s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def shared(pg):
    return pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))")


def enr(pg):
    return [e for e in shared(pg)['enrollments'] if e['id'] == EID][0]


def go_groups(pg, panel):
    if panel == 'director':
        pg.evaluate("()=>showDirectorView('groups')")
    else:
        pg.locator('a[data-manager-view=groups]').first.click()
    pg.wait_for_timeout(900)


def open_card(pg, panel):
    go_groups(pg, panel)
    pg.locator('button.group-open[data-group="A 214"]').first.click()
    pg.wait_for_timeout(1000)
    pg.locator('[data-student-profile]').first.click()
    pg.wait_for_timeout(1000)


def new_page(br, panel, sid, stored, del_charge, debts):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid, stored, del_charge, debts)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return pg


def run_panel(br, panel, sid):
    print('--- ' + panel)
    # 1) Kamila holati: jadvalda qarz yo'q (to'lov o'chirilgan), saqlangan balans -480 000
    pg = new_page(br, panel, sid, -480000, True, [])
    open_card(pg, panel)
    ck(panel + ': ogohlantirish ko‘rinadi', pg.locator('.sx-balwarn').count() >= 1)
    ck(panel + ': ogohlantirishda summa', '480' in pg.locator('.sx-balwarn').first.inner_text())
    # tuzatish: sababsiz saqlanmaydi
    pg.locator('[data-profile-balfix]').first.click()
    pg.wait_for_timeout(500)
    d = pg.locator('dialog[open]').last
    ck(panel + ': tuzatish dialogi ochildi', 'balansni tuzatish' in d.inner_text().lower())
    d.locator('input[name=target]').fill('0')
    d.locator('button[type=submit]').click()
    pg.wait_for_timeout(300)
    ck(panel + ': sababsiz saqlanmadi', enr(pg)['balance'] == -480000)
    d.locator('textarea[name=reason]').fill('abc')
    d.locator('button[type=submit]').click()
    pg.wait_for_timeout(300)
    ck(panel + ': qisqa sabab qabul qilinmadi', enr(pg)['balance'] == -480000)
    d.locator('input[name=target]').fill('abc')
    d.locator('textarea[name=reason]').fill('Dekabr toloyi olib tashlangan, balans qolib ketgan')
    d.locator('button[type=submit]').click()
    pg.wait_for_timeout(300)
    ck(panel + ': noto‘g‘ri son qabul qilinmadi', enr(pg)['balance'] == -480000)
    d.locator('input[name=target]').fill('0')
    d.locator('button[type=submit]').click()
    pg.wait_for_timeout(900)
    e = enr(pg)
    ck(panel + ': saqlangan balans 0', e['balance'] == 0, e)
    evs = [x for x in shared(pg)['events'] if x.get('personId') == PID and 'Balans tuzatildi' in (x.get('text') or '')]
    ck(panel + ': hodisa yozildi', len(evs) == 1 and 'Dekabr' in (evs[0].get('reason') or '') and evs[0].get('actor'), evs)
    ck(panel + ': ogohlantirish yo‘qoldi', pg.locator('.sx-balwarn').count() == 0)
    ck(panel + ': balans 0 ko‘rinadi', '480' not in pg.locator('.sx2-bal').first.inner_text(), pg.locator('.sx2-bal').first.inner_text())
    ck(panel + ': xato yo‘q', not pg.errs, pg.errs)
    # qo'lda yana tuzatish: menyudan (ogohlantirishsiz ham ochiladi), musbat va minusli son
    pg.locator('[data-payment-menu]').first.click()
    pg.locator('[data-profile-balfix]').first.click()
    pg.wait_for_timeout(500)
    d = pg.locator('dialog[open]').last
    d.locator('input[name=target]').fill('−150 000')
    d.locator('textarea[name=reason]').fill('Sinov: minusli son')
    d.locator('button[type=submit]').click()
    pg.wait_for_timeout(700)
    ck(panel + ': minusli son (−150 000) saqlandi', enr(pg)['balance'] == -150000, enr(pg))
    pg.context.close()

    # 2) Qo'shimcha qarzdorlik bilan bog'langan balans: ogohlantirish yo'q
    debts = [{'id': 'd1', 'personId': PID, 'enrollmentId': EID, 'name': 'Test Oquvchi', 'group': 'A 214', 'balance': -50000, 'expected': 50000,
              'promise': TODAY, 'status': 'Bugun', 'branch': '26-mikrorayon', 'service': 'Kitob', 'source': 'additional-service'}]
    pg = new_page(br, panel, sid, -50000, True, debts)
    open_card(pg, panel)
    ck(panel + ': bog‘langan qarzda ogohlantirish yo‘q', pg.locator('.sx-balwarn').count() == 0)
    ck(panel + ': bog‘langan qarz balansda ko‘rinadi', '50' in pg.locator('.sx2-bal').first.inner_text())
    pg.context.close()

    # 3) Yozuvni olib tashlash dialogida saqlangan balans eslatmasi (jadval qarzi saqlangan, +100 000 ortiqcha balans)
    pg = new_page(br, panel, sid, 100000, False, [])
    open_card(pg, panel)
    tog = pg.locator('[data-payment-menu-toggle]')
    if tog.count():
        tog.first.click()
        pg.wait_for_timeout(300)
        pg.locator('[data-ledger-del]').first.click()
        pg.wait_for_timeout(500)
        t = pg.locator('dialog[open]').last.inner_text()
        ck(panel + ': olib tashlashda eslatma', 'saqlangan' in t.lower() and '100' in t, t[:300])
    else:
        ck(panel + ': jadval yozuvi menyusi topildi', False)
    pg.context.close()

    # 4) Qarzdorlar ro'yxatida belgi
    pg = new_page(br, panel, sid, -480000, True, [])
    info = pg.evaluate("()=>{const x=NewActionDebt.info('%s');return x&&{odd:x.odd,debt:x.debt}}" % EID)
    ck(panel + ': Qarzdorlar info.odd', bool(info) and info['odd'] is True and info['debt'] == 480000, info)
    pg.context.close()
    pg = new_page(br, panel, sid, -50000, True, debts)
    info = pg.evaluate("()=>{const x=NewActionDebt.info('%s');return x&&{odd:x.odd,debt:x.debt}}" % EID)
    ck(panel + ': bog‘langan qarzda odd=false', bool(info) and info['odd'] is False, info)
    # 5) qayta muzlatish previousStatus ni buzmasin
    r = pg.evaluate("""()=>{const S=DirectorStore;S.change('%s','freeze',{start:'%s',end:'9999-12-31',reason:'bir'});S.change('%s','freeze',{start:'%s',end:'9999-12-31',reason:'ikki'});
      const e=S.enrollment('%s');const a={st:e.status,prev:e.previousStatus};S.change('%s','unfreeze',{date:'%s'});return {a,after:S.enrollment('%s').status}}""" % (EID, TODAY, EID, TODAY, EID, EID, TODAY, EID))
    ck(panel + ': qayta muzlatishda previousStatus saqlanadi', r['a']['st'] == 'Muzlatilgan' and r['a']['prev'] == 'Faol' and r['after'] == 'Faol', r)
    pg.context.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        run_panel(br, 'manager', 'FM-026')
        run_panel(br, 'admin', 'A-026')
        run_panel(br, 'director', 'D-001')
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
