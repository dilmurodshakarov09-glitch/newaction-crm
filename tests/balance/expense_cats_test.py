"""Xarajat kategoriyalari (expense-cats.js): qo'shish (tugma va Enter), olib tashlash, tiklash, yozilgan forma yo'qolmasligi, admin ro'yxati.
python3 tests/balance/expense_cats_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8796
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
    s = seed(sid); s['newActionFinanceMockV1'] = {'payments': [], 'debts': [], 'payroll': [], 'expenses': [{'id': 7, 'date': TODAY, 'name': 'Suv', 'staff': 'x', 'amount': 50000, 'branch': '26-mikrorayon', 'method': 'Naqd', 'reason': '', 'category': 'Boshqa', 'createdAt': TODAY + 'T01:00:00.000Z', 'recipient': 'y'}]}
    return s
OPT = "[...document.querySelectorAll('#fin-add-expense [name=category] option')].map(o=>o.value)"
CUR = "document.querySelector('#fin-add-expense [name=category]').value"
FIN = "JSON.parse(localStorage.getItem('newActionFinanceMockV1')).expenses"
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            sd = data(sid); sd['newActionExpenseCategoriesDemoV1'] = ['Mr Dilmurod', '65165']; sd['newActionFinanceMockV1']['expenses'][0]['category'] = 'Kommunal'
            pg = newpage(br, sd, panel + '.html', 1500)
            pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(600)
            pg.click('#view-finance [data-fin-tab=expenses]'); pg.wait_for_timeout(600)
            ck(panel + ': qo‘shilgan kategoriyalar ro‘yxatda', {'Mr Dilmurod', '65165', 'Ijara'} <= set(pg.evaluate(OPT)), pg.evaluate(OPT))
            if panel == 'admin':
                ck('admin: qo‘sha/olib tashlay olmaydi', pg.locator('#fin-category-name').count() == 0 and pg.locator('[data-cat-del]').count() == 0)
            else:
                ck(panel + ': kategoriya bo‘limi avval yopiq', not pg.locator('#fin-category-name').is_visible()); pg.click('.fin-cat-box > summary'); pg.wait_for_timeout(100)
                pg.fill('#fin-add-expense [name=name]', 'Qalam'); pg.fill('#fin-add-expense [name=amount]', '30000')
                pg.fill('#fin-category-name', 'Kanselyariya'); pg.click('#fin-category-add'); pg.wait_for_timeout(200)
                ck(panel + ': tugma bilan qo‘shildi va tanlandi', pg.evaluate(CUR) == 'Kanselyariya' and 'qo‘shildi' in pg.inner_text('#fin-category-status'), pg.inner_text('#fin-category-status'))
                pg.evaluate("document.dispatchEvent(new CustomEvent('director:finance-changed'))"); pg.wait_for_timeout(500)
                ck(panel + ': moliya yangilansa yozilganlar yo‘qolmaydi', pg.evaluate(CUR) == 'Kanselyariya' and pg.input_value('#fin-add-expense [name=name]') == 'Qalam' and pg.input_value('#fin-add-expense [name=amount]').replace(' ', '') == '30000')
                pg.fill('#fin-category-name', 'Suv'); pg.press('#fin-category-name', 'Enter'); pg.wait_for_timeout(200)
                ck(panel + ': Enter bilan ham qo‘shiladi', pg.evaluate(CUR) == 'Suv' and len(pg.evaluate(FIN)) == 1)
                pg.fill('#fin-category-name', 'kanselyariya'); pg.click('#fin-category-add'); pg.wait_for_timeout(200)
                ck(panel + ': takror qo‘shilmaydi, borini tanlaydi', pg.evaluate(CUR) == 'Kanselyariya' and pg.evaluate(OPT).count('Kanselyariya') == 1 and 'kanselyariya' not in pg.evaluate(OPT))
                pg.fill('#fin-add-expense [name=recipient]', 'Ali'); pg.fill('#fin-add-expense [name=amount]', '500'); pg.click('#fin-add-expense button.primary'); pg.wait_for_timeout(400)
                ck(panel + ': rad etilsa forma joyida', pg.input_value('#fin-add-expense [name=name]') == 'Qalam' and len(pg.evaluate(FIN)) == 1)
                pg.fill('#fin-add-expense [name=amount]', '30000'); pg.click('#fin-add-expense button.primary'); pg.wait_for_timeout(600)
                e = pg.evaluate(FIN)[-1]
                ck(panel + ': yangi kategoriya bilan saqlandi, forma tozalandi', e['name'] == 'Qalam' and e['category'] == 'Kanselyariya' and pg.input_value('#fin-add-expense [name=name]') == '', e)
            if panel == 'manager': ck('manager: olib tashlash yo‘q (faqat direktor)', pg.locator('[data-cat-del]').count() == 0)
            if panel == 'director':
                n0 = pg.evaluate(FIN); ck('ochiq holat saqlanadi', pg.locator('#fin-category-name').is_visible())
                if os.environ.get('SHOTS'): pg.locator('.fin-expense-top').screenshot(path=os.environ['SHOTS'] + '/cats.png')
                pg.click('[data-cat-del="65165"]'); ck('bir marta bosish o‘chirmaydi', '65165' in pg.evaluate(OPT))
                pg.click('[data-cat-del="65165"]'); pg.wait_for_timeout(200)
                ck('qo‘shilgan kategoriya olib tashlandi', '65165' not in pg.evaluate(OPT) and '65165' not in pg.evaluate("localStorage.newActionExpenseCategoriesDemoV1"))
                pg.click('[data-cat-del="Kommunal"]'); pg.click('[data-cat-del="Kommunal"]'); pg.wait_for_timeout(200)
                ck('standart (ishlatilgan) ham olinadi, xarajat va filtr joyida', 'Kommunal' not in pg.evaluate(OPT) and pg.evaluate(FIN) == n0 and 'Kommunal' in pg.evaluate("[...document.querySelectorAll('#fe-category option')].map(o=>o.value)") and 'Kommunal' in pg.inner_text('#fe-table'))
                pg.click('#view-finance [data-fin-tab=payments]'); pg.wait_for_timeout(400); pg.click('#view-finance [data-fin-tab=expenses]'); pg.wait_for_timeout(600)
                ck('qayta ochilganda ham yo‘q', not {'Kommunal', '65165'} & set(pg.evaluate(OPT)), pg.evaluate(OPT))
                pg.locator('#fe-table [data-payment-menu-toggle]').last.click(); pg.locator('[data-fin-record="expenses"][data-action="edit"]:visible').first.click(); pg.wait_for_timeout(400)
                o = pg.evaluate("[...document.querySelectorAll('dialog[open] [name=category] option')].map(o=>o.textContent)")
                ck('tahrirlash oynasida: eski kategoriya saqlanadi, olinganlari yo‘q', 'Kommunal' in o and '65165' not in o and 'Kanselyariya' in o, o); pg.locator('dialog[open] [data-close], dialog[open] header button').first.click()
                pg.fill('#fin-category-name', 'Kommunal'); pg.click('#fin-category-add'); pg.wait_for_timeout(200)
                ck('qayta qo‘shilsa tiklanadi', pg.evaluate(CUR) == 'Kommunal' and pg.evaluate("localStorage.newActionExpenseCatsOffV1").count('Kommunal') == 0)
            # butun formani yashirish / ochish
            vis = lambda: pg.locator('#fin-add-expense [name=name]').is_visible()
            pg.fill('#fin-add-expense [name=name]', 'Yarim'); pg.click('.fin-form-toggle'); a = vis(); pg.evaluate("document.dispatchEvent(new CustomEvent('director:finance-changed'))"); pg.wait_for_timeout(400); b = vis()
            if os.environ.get('SHOTS'): pg.locator('.fin-expense-top').screenshot(path=os.environ['SHOTS'] + f'/off_{panel}.png')
            pg.reload(); pg.wait_for_timeout(2500); pg.evaluate("showDirectorView('finance')"); pg.wait_for_timeout(600); pg.click('#view-finance [data-fin-tab=expenses]'); pg.wait_for_timeout(600); c = vis()
            pg.click('.fin-form-toggle'); ck(panel + ': forma yashirinadi, qayta ochilganda ham yashirin, tugma bilan ochiladi', (a, b, c, vis()) == (False, False, False, True), (a, b, c, vis()))
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
