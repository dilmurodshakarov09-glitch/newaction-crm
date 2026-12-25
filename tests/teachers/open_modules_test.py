"""Modul ochilishi uchdan-uchgacha (Dilmurod, 2026-12-25): ustoz Davomatda «5 a/b» ni tanlaydi → o'quvchida 5-modulning faqat 1-qismi ochiladi,
o'tgan darslardagi modullar ochiq qoladi; darsga kelmagan o'quvchi ularni ishlasa reyting bali oladi va ustoz jurnalida ko'rinadi.
Soxta ma'lumot, bulutsiz; ustoz va o'quvchi sahifasi bitta brauzer xotirasida.
Ishga tushirish:  python3 tests/teachers/open_modules_test.py"""
import datetime, json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8811
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
SN = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
TD = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)).date()   # Toshkent sanasi (panel ham shunday hisoblaydi)
D = lambda k: (TD - datetime.timedelta(days=k)).isoformat()
START = D(20)
SH = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))"


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def grp(name, **x):
    g = {'days': ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000,
         'branch': '21-mikrorayon', 'course': 'Elementary', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12,
         'direction': 'Ingliz tili', 'startDate': START, 'endDate': '2028-10-06'}
    g.update(x)
    return g


def les(i, g, k, topic):
    return {'id': f'l{i}', 'type': 'group-module', 'group': g, 'lessonDate': D(k), 'date': D(k), 'at': D(k) + 'T09:00:00.000Z', 'topic': topic, 'actor': 'Test Ustoz'}


def bank():
    it = {}
    for lv, m in [('Elementary', 3), ('Elementary', 4), ('Elementary', 5), ('Beginner', 10)]:
        for p in (1, 2):
            it[f'{lv}|{m}|Reading {p}'] = {'topic': f'{lv} {m} {p}', 'title': f'{lv} {m} {p}', 'pass': 'Text', 'max': 5, 'time': 5,
                                           'qs': [{'q': 'Savol', 'o': ['ha', 'yo‘q'], 'a': 0}, {'q': 'Savol 2', 'o': ['ha', 'yo‘q'], 'a': 0}]}
    return it


SEED = {'newActionDemoOffV1': '1', 'newActionContentV1': {'v': 1, 'items': bank()},
        'newActionStaffRegistryV1': {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21',
                                               'branch': '21-mikrorayon', 'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}], 'history': []},
        'newActionDirectorSharedV1': {
            'groups': [grp('EL', module='4-modul', part='c/d', skills={'3': SN, '4cd': SN}),
                       grp('TB', course='Multilevel Turbo', level='Beginner', module='10-modul', part='a/b', skills={'10': SN})],
            'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33', 'pin': '1234'}, {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 34', 'pin': '1234'}],
            'enrollments': [{'id': 'e1', 'group': 'EL', 'joined': START, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {D(4): 'absent', D(2): 'present'}},
                            {'id': 'e2', 'group': 'TB', 'joined': START, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {D(2): 'present'}}],
            'events': [les(1, 'EL', 4, '3 a/b'), les(2, 'EL', 2, '4 c/d'), les(3, 'TB', 2, 'Beginner · 10 a/b')], 'marketingShares': {}}}


def ctx_new(br):
    c = br.new_context(viewport={'width': 390, 'height': 844})
    c.add_init_script("(()=>{const seed=%s;try{if(!localStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));localStorage.setItem('__seeded','1')}}catch(e){}})()" % json.dumps(SEED))
    return c


def open_page(c, panel, session=None):
    pg = c.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    if session:
        pg.add_init_script("try{sessionStorage.setItem('naStudentSession','%s')}catch(e){}" % session)
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return pg


def group(pg, name, tab):
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '1110')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(400)
    pg.locator(f'[data-group="{name}"]').first.click()
    pg.wait_for_timeout(500)
    pg.locator(f'[data-gtab="{tab}"]').first.click()
    pg.wait_for_timeout(500)


def nav(pg, p):
    pg.evaluate("(p)=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.appendChild(b);b.click();b.remove()}", p)
    pg.wait_for_timeout(400)


def opened(pg):
    nav(pg, 'modules')
    return pg.evaluate("()=>[...document.querySelectorAll('#v [data-act=\"mod\"][data-p]')].map(b=>(b.dataset.lv!=null?b.dataset.lv+':':'')+b.dataset.m+(b.dataset.p==='2'?'c':'a')).join(' ')")


def chips(pg):
    return [x.strip() for x in pg.locator('[data-open] .status-pill').all_inner_texts()]


def submit(pg):
    pg.locator('#v [data-act="submit"]').click()
    pg.wait_for_timeout(300)
    pg.locator('dialog[open] button', has_text='Topshirish').click()
    pg.wait_for_timeout(600)


def solve(pg, m, p):
    """O'quvchi yo'li: Modullar → Ochish → Reading → Boshlash → javob → topshirish."""
    nav(pg, 'modules')
    pg.locator(f'#v [data-act="mod"][data-m="{m}"][data-p="{p}"]').first.click()
    pg.wait_for_timeout(300)
    pg.locator('#v .sec[data-s="Reading"]').click()
    pg.wait_for_timeout(300)
    pg.locator('#v [data-act="start"]').click()
    pg.wait_for_timeout(400)
    for i in (0, 1):
        pg.locator('#v label:visible', has_text='ha').nth(i).click()
    pg.wait_for_timeout(200)
    submit(pg)
    return pg.locator('#v').inner_text()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        c = ctx_new(br)
        s = open_page(c, 'student', 'p1')
        ck('boshlang‘ich holat (ustoz 4 c/d da): 3 a/b, 4 a/b, 4 c/d ochiq', opened(s) == '3a 4a 4c', opened(s))
        s.close()

        t = open_page(c, 'teacher')
        group(t, 'EL', 'Davomat')
        ck('ustoz: bugungi dars uchun modul so‘raladi', t.locator('#lm-sel').count() == 1)
        ck('ustoz: tanlash oynasida qism qoidasi aytilgan', 'faqat tanlangan qism' in t.locator('.lm-pick').inner_text(), t.locator('.lm-pick').inner_text())
        t.select_option('#lm-sel', '5-1')
        t.wait_for_timeout(700)
        g = t.evaluate(SH)['groups'][0]
        ck('ustoz: 5 a/b saqlandi', g['module'] == '5-modul' and g['part'] == 'a/b', g)
        t.locator('[data-mark][data-v="absent"]').first.click()
        t.wait_for_timeout(500)
        ck('ustoz: o‘quvchi bugun «Yo‘q» deb belgilandi', t.evaluate(SH)['enrollments'][0]['marks'].get(TD.isoformat()) == 'absent')
        t.locator('[data-gtab="Modul"]').first.click()
        t.wait_for_timeout(500)
        ck('ustoz Modul bo‘limi: «Ochilgan modullar» o‘quvchidagi bilan bir xil', chips(t) == ['3 a/b', '4 a/b', '4 c/d', '5 a/b'], chips(t))
        ck('ustoz Modul bo‘limi: izoh yangi qoida bo‘yicha', 'faqat 1-qismi' in t.locator('body').inner_text() and 'ochiq qoladi' in t.locator('body').inner_text())

        s = open_page(c, 'student', 'p1')
        ck('o‘quvchi: 5-modulning faqat 1-qismi ochildi, oldingilari yopilmadi', opened(s) == '3a 4a 4c 5a', opened(s))
        txt = solve(s, 3, 1)
        ck('o‘quvchi (3 a/b darsiga kelmagan): topshiriqni bajardi, birinchi urinish reytingga hisoblanadi', '5/5' in txt.replace('\n', '') and 'reytingga hisoblanadi' in txt, txt[:300])
        txt = solve(s, 5, 1)
        ck('o‘quvchi (bugun ham kelmagan): 5 a/b ni ham ishladi', 'reytingga hisoblanadi' in txt, txt[:300])
        a = s.evaluate("()=>JSON.parse(localStorage.getItem('newActionStudentAppV1')).u.p1.attempts.map(a=>[a.mod,a.sec,a.score,a.first])")
        ck('urinishlar saqlandi: 3 va 5-modul, 5 balldan', a == [[3, 'Reading 1', 5, True], [5, 'Reading 1', 5, True]], a)
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.close()

        t.reload()
        t.wait_for_timeout(2500)
        group(t, 'EL', 'Jurnal')
        if t.locator('[data-jrt="pts"]').count():
            t.locator('[data-jrt="pts"]').first.click()
            t.wait_for_timeout(400)
        txt = t.locator('body').inner_text()
        ck('ustoz jurnali: kelmagan o‘quvchining shu oy bali 10', '10' in txt.split('Oquvchi Bir')[-1][:12], txt[-400:])
        t.locator('[data-gtab="Modul"]').first.click()
        t.wait_for_timeout(400)
        t.select_option('#mod-sel', '5-2')
        t.wait_for_timeout(600)
        ck('ustoz 5 c/d ni tanladi: ochilganlar to‘ldi', chips(t) == ['3 a/b', '4 a/b', '4 c/d', '5 a/b', '5 c/d'], chips(t))
        s = open_page(c, 'student', 'p1')
        ck('o‘quvchi: endi 5 c/d ham ochiq', opened(s) == '3a 4a 4c 5a 5c', opened(s))
        s.close()

        # Turbo: ustoz yangi darajaga o'tdi — oldingi daraja modullari ochiq qoladi
        group(t, 'TB', 'Davomat')
        t.select_option('#lm-lv', '1')
        t.wait_for_timeout(300)
        t.select_option('#lm-sel', '1-1-1')
        t.wait_for_timeout(700)
        t.locator('[data-gtab="Modul"]').first.click()
        t.wait_for_timeout(400)
        ck('Turbo ustoz: Elementary 1 a/b va Beginner 10 a/b ochiq ko‘rinadi', chips(t) == ['1 a/b', '10 a/b'] and 'OCHILGAN MODULLAR · BEGINNER' in t.locator('body').inner_text().upper(), chips(t))
        s = open_page(c, 'student', 'p2')
        ck('Turbo o‘quvchi: Beginner 10 a/b va Elementary 1 a/b', opened(s) == '0:10a 1a', opened(s))
        s.locator('details[data-lv="0"] summary').click()
        s.locator('details[data-lv="0"] [data-act="mod"]').first.click()
        s.wait_for_timeout(300)
        s.locator('#v .sec[data-s="Reading"]').click()
        s.wait_for_timeout(300)
        s.locator('#v [data-act="start"]').click()
        s.wait_for_timeout(400)
        s.reload()   # sahifa yopilib qayta ochilsa ham urinish o'z darajasida qoladi
        s.wait_for_timeout(2500)
        nav(s, 'modules')
        s.locator('details[data-lv="0"] summary').click()
        s.locator('details[data-lv="0"] [data-act="mod"]').first.click()
        s.wait_for_timeout(300)
        s.locator('#v .sec[data-s="Reading"]').click()
        s.wait_for_timeout(400)
        for i in (0, 1):
            s.locator('#v label:visible', has_text='ha').nth(i).click()
        submit(s)
        a = s.evaluate("()=>JSON.parse(localStorage.getItem('newActionStudentAppV1')).u.p2.attempts.map(a=>[a.lv,a.mod,a.sec,a.score,a.first])")
        ck('Turbo o‘quvchi: o‘tilgan Beginner 10 a/b ni ishladi (daraja 0)', a == [[0, 10, 'Reading 1', 5, True]], a)
        ck('Turbo o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        ck('ustoz: JS xato yo‘q', not t.errs, t.errs)
        c.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
