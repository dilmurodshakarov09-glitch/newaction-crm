"""«Individual» ingliz tili guruhlari (Dilmurod, 2026-12-25: «Ha, qo'shilsin»): kurs nomida daraja yo'q, shuning uchun ustoz avval darajani
(Beginner…Intermediate), keyin modulni tanlaydi (Davomat va Modul bo'limida). O'quvchida o'sha daraja darslari chiqadi; daraja tanlanmaguncha
namuna matn emas, «ustoz darajani tanlagach ochiladi» yozuvi turadi. Darajasiz yozilgan eski mavzular ustoz birinchi tanlagan darajaniki.
Ball 2 ga BO'LINMAYDI (Turbo'dan farqi). «Individual Rus»ga tegmaydi. Soxta ma'lumot, bulutsiz.
Ishga tushirish:  python3 tests/teachers/individual_test.py"""
import datetime, json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8813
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
    for lv in ('Beginner', 'Elementary', 'Pre-Intermediate'):
        for m in (1, 3, 4):
            for p in (1, 2):
                it[f'{lv}|{m}|Reading {p}'] = {'topic': f'{lv} {m} {p}', 'title': f'{lv} dars {m} {p}', 'pass': f'Bu {lv} matni {m} {p}', 'max': 5, 'time': 5,
                                               'qs': [{'q': 'Savol', 'o': ['ha', 'yo‘q'], 'a': 0}, {'q': 'Savol 2', 'o': ['ha', 'yo‘q'], 'a': 0}]}
    return it


IND = {'course': 'Individual'}
SEED = {'newActionDemoOffV1': '1', 'newActionContentV1': {'v': 1, 'items': bank()},
        'newActionStaffRegistryV1': {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21',
                                               'branch': '21-mikrorayon', 'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili', 'Rus tili']}], 'history': []},
        'newActionDirectorSharedV1': {
            'groups': [grp('IN', **IND, module='4-modul', part='a/b', skills={'3': SN, '4': SN, '1cd': SN, '2cd': SN, '3cd': SN}),
                       grp('IL', **IND, level='Elementary', module='12-modul', part='c/d', skills={'12cd': SN}),
                       grp('IP', course='Individual 500,000', level='Elementary', module='4-modul', part='a/b', skills={'4': SN}),
                       grp('IE', **IND, module='2-modul', part='a/b', skills={'2': SN}),
                       grp('IR', course='Individual Rus', direction='Rus tili', book='Rus tili', klevel=1, kmod=2)],
            'people': [{'id': f'p{i}', 'name': f'Oquvchi {n}', 'phone': f'+998 90 111 22 3{i}', 'pin': '1234'} for i, n in enumerate(['Bir', 'Ikki', 'Uch', 'Tort', 'Besh'], 1)],
            'enrollments': [{'id': f'e{i}', 'group': g, 'joined': START, 'status': 'Faol', 'personId': f'p{i}', 'balance': 0, 'marks': {}}
                            for i, g in enumerate(['IN', 'IL', 'IP', 'IE', 'IR'], 1)],
            'events': [les(1, 'IN', 9, '1 c/d'), les(2, 'IN', 6, '2 c/d'), les(3, 'IN', 4, '3 c/d'), les(4, 'IN', 2, '4 a/b'),
                       les(5, 'IL', 8, '11 c/d'), les(6, 'IL', 3, 'Elementary · 12 c/d'),
                       les(7, 'IP', 7, '3 a/b'),
                       {'id': 'ge1', 'type': 'group-edit', 'group': 'IP', 'date': D(5), 'at': D(5) + 'T09:00:00.000Z', 'changes': 'Kurs: Individual → Individual 500,000'},
                       les(8, 'IP', 4, 'Elementary · 4 a/b'),
                       les(9, 'IE', 1, '2 a/b')], 'marketingShares': {}}}
SEED['newActionDirectorSharedV1']['enrollments'][0]['marks'] = {D(4): 'absent', D(2): 'present'}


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


def body(pg):
    return pg.locator('body').inner_text()


def opts(pg, sel):
    return pg.evaluate("(s)=>[...document.querySelectorAll(s+' option')].filter(o=>o.value).map(o=>o.value)", sel)


def pick(pg, sel, val, wait=600):
    if pg.locator(sel).count() and val in opts(pg, sel):
        pg.select_option(sel, val)
        pg.wait_for_timeout(wait)
        return True
    fails.append(f'tanlab bo‘lmadi: {sel} {val}')
    return False


def g_of(pg, n):
    return next(g for g in pg.evaluate(SH)['groups'] if g['name'] == n)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        c = ctx_new(br)
        # ---------- daraja tanlanmagan holat
        s = open_page(c, 'student', 'p1')
        nav(s, 'home')
        ck('o‘quvchi (daraja yo‘q): bosh sahifada sababi yozilgan', 'darajasini hali tanlamagan' in s.locator('#v').inner_text(), s.locator('#v').inner_text()[:500])
        ck('o‘quvchi (daraja yo‘q): hech bir modul ochiq emas', opened(s) == '', opened(s))
        ck('o‘quvchi (daraja yo‘q): Modullar sahifasida ham izoh, «Beginner» deb ko‘rsatilmaydi',
           'darajasini hali tanlamagan' in s.locator('#v').inner_text() and 'Beginner' not in s.locator('#v').inner_text(), s.locator('#v').inner_text()[:400])
        ck('o‘quvchi (daraja yo‘q): JS xato yo‘q', not s.errs, s.errs)
        s.close()

        # ---------- ustoz: Davomatda daraja + modul
        t = open_page(c, 'teacher')
        group(t, 'IN', 'Davomat')
        ck('ustoz: sarlavhada daraja tanlanmagani aytiladi', 'Daraja tanlanmagan' in t.locator('.tc-modline').inner_text(), t.locator('.tc-modline').inner_text())
        ck('ustoz: Daraja tanlovi bor, oldindan belgilanmagan', t.locator('#lm-lv').count() == 1 and t.locator('#lm-lv').input_value() == '')
        ck('ustoz: daraja tanlanmaguncha modul ro‘yxati bo‘sh, davomat yopiq', opts(t, '#lm-sel') == [] and t.locator('[data-mark]').count() == 0, opts(t, '#lm-sel')[:4])
        txt = t.locator('.lm-pick').inner_text() if t.locator('.lm-pick').count() else ''
        ck('ustoz: oynada Turbo haqida gap yo‘q', 'TURBO' not in txt.upper() and 'daraja va modulni tanlang' in txt, txt[:300])
        if pick(t, '#lm-lv', '1', 300):
            o = opts(t, '#lm-sel')
            ck('ustoz: Elementary — 12 modul × 2 qism', len(o) == 24 and '4-2-1' in o, o)
            lab = t.evaluate("()=>[...document.querySelectorAll('#lm-sel option')].filter(o=>o.textContent.includes('oxirgi')).map(o=>o.value)")
            ck('ustoz: oxirgi o‘tilgan 4 a/b belgilab ko‘rsatiladi', lab == ['4-1-1'], lab)
            ck('ustoz: modul tanlanmaguncha hech narsa saqlanmaydi', not g_of(t, 'IN').get('level'))
            pick(t, '#lm-sel', '4-2-1')
        g = g_of(t, 'IN')
        ck('ustoz: daraja, modul va qism saqlandi', g.get('level') == 'Elementary' and g['module'] == '4-modul' and g['part'] == 'c/d', g)
        ck('ustoz: birinchi tanlovda oldin ochilgan skillar o‘chib ketmaydi', set(g['skills']) == {'3', '4', '1cd', '2cd', '3cd', '4cd'}, g['skills'].keys())
        ev = [e for e in t.evaluate(SH)['events'] if e.get('type') == 'group-module' and e['group'] == 'IN' and e.get('lessonDate') == TD.isoformat()]
        ck('ustoz: dars mavzusi «Elementary · 4 c/d»', [e['topic'] for e in ev] == ['Elementary · 4 c/d'], ev)
        ck('ustoz: tanlagach davomat ochildi', t.locator('[data-mark]').count() == 3)
        ck('ustoz: sarlavhada daraja ko‘rinadi', 'Elementary' in t.locator('.tc-modline').inner_text(), t.locator('.tc-modline').inner_text())
        t.locator('[data-gtab="Modul"]').first.click()
        t.wait_for_timeout(500)
        txt = body(t)
        ALLC = ['1 a/b', '1 c/d', '2 a/b', '2 c/d', '3 a/b', '3 c/d', '4 a/b', '4 c/d']
        ck('Modul bo‘limi: oldin o‘tilgan (darajasiz yozilgan) modullar ham ochiq', chips(t) == ALLC, chips(t))
        ck('Modul bo‘limi: Turbo va «2 ga bo‘lin» matni yo‘q', 'TURBO' not in txt.upper() and '2 ga bo‘lin' not in txt)
        ck('Modul bo‘limi: joriy daraja tanlangan', t.locator('#mod-lv').count() == 1 and t.locator('#mod-lv').input_value() == '1')

        # ---------- o'quvchi: shu daraja darslari, ball to'liq
        s = open_page(c, 'student', 'p1')
        nav(s, 'home')
        ck('o‘quvchi: bosh sahifada daraja', 'Individual · Elementary' in s.locator('#v').inner_text(), s.locator('#v').inner_text()[:600])
        ck('o‘quvchi: o‘tilgan va joriy modullar ochiq', opened(s) == '1a 1c 2a 2c 3a 3c 4a 4c', opened(s))
        if s.locator('#v [data-act="mod"][data-m="3"][data-p="1"]').count():
            s.locator('#v [data-act="mod"][data-m="3"][data-p="1"]').first.click()
            s.wait_for_timeout(300)
            s.locator('#v .sec[data-s="Reading"]').click()
            s.wait_for_timeout(300)
            s.locator('#v [data-act="start"]').click()
            s.wait_for_timeout(400)
            txt = s.locator('#v').inner_text()
            ck('o‘quvchi: Elementary darsi chiqdi (namuna matn emas)', 'Bu Elementary matni 3 1' in txt, txt[:400])
            for i in (0, 1):
                s.locator('#v label:visible', has_text='ha').nth(i).click()
            s.wait_for_timeout(200)
            submit(s)
        a = s.evaluate("()=>(JSON.parse(localStorage.getItem('newActionStudentAppV1')||'{}').u||{p1:{}}).p1.attempts.map(a=>[a.lv,a.mod,a.sec,a.score,a.first])")
        ck('o‘quvchi: urinish darajasi bilan yozildi', a == [[1, 3, 'Reading 1', 5, True]], a)
        p = s.evaluate("()=>__naStuT.ptsFirst('p1','IN',__naStuT.curM())")
        ck('o‘quvchi: ball 2 ga bo‘linmaydi (5)', p == 5, p)
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.close()
        t.reload()
        t.wait_for_timeout(2500)
        group(t, 'IN', 'Jurnal')
        if t.locator('[data-jrt="pts"]').count():
            t.locator('[data-jrt="pts"]').first.click()
            t.wait_for_timeout(400)
        txt = body(t)
        ck('ustoz jurnali: to‘liq 5 ball', txt.split('Oquvchi Bir')[-1].split()[0] == '5', txt.split('Oquvchi Bir')[-1][:60])
        ck('ustoz jurnali: Turbo izohi yo‘q', 'Turbo' not in txt)
        t.locator('[data-gtab="Reyting ballari"]').first.click()
        t.wait_for_timeout(400)
        ck('ustoz «Reyting ballari»: daraja yozilgan', 'Elementary' in body(t).split('Ballar o‘quvchi panelidagi')[-1], body(t)[-400:])

        # ---------- xato daraja shu kuni to'g'rilansa
        t.locator('[data-gtab="Modul"]').first.click()
        t.wait_for_timeout(400)
        pick(t, '#mod-lv', '0', 300)
        pick(t, '#mod-sel', '4-2-0')
        ck('daraja shu kuni to‘g‘rilansa: o‘tilgan modullar yangi darajaga o‘tadi', g_of(t, 'IN').get('level') == 'Beginner' and chips(t) == ALLC, chips(t))

        # ---------- keyingi daraja: oldingisi ochiq qoladi
        group(t, 'IL', 'Davomat')
        ck('IL: joriy daraja belgilangan', t.locator('#lm-lv').count() == 1 and t.locator('#lm-lv').input_value() == '1')
        pick(t, '#lm-lv', '2', 300)
        pick(t, '#lm-sel', '1-1-2')
        ck('IL: yangi daraja, oldingi daraja belgilari tozalandi', g_of(t, 'IL').get('level') == 'Pre-Intermediate' and list(g_of(t, 'IL')['skills']) == ['1'], g_of(t, 'IL'))
        s = open_page(c, 'student', 'p2')
        ck('IL o‘quvchi: Elementary 11–12 va Pre-Intermediate 1 a/b ochiq', opened(s) == '1:11a 1:11c 1:12a 1:12c 1a', opened(s))
        ck('IL o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.close()

        # ---------- kurs nomiga narx qo'shilgan bo'lsa ham tarix uzilmaydi
        s = open_page(c, 'student', 'p3')
        ck('IP: «Individual 500,000» — 3 a/b va 4 a/b ochiq', opened(s) == '3a 4a', opened(s))
        s.close()

        # ---------- darajasiz guruhda avval eski sana to'ldirilsa ham daraja saqlanadi
        group(t, 'IE', 'Davomat')
        t.locator(f'[data-gdate="{D(3)}"], .tc-dates [data-date="{D(3)}"]').first.click()
        t.wait_for_timeout(500)
        pick(t, '#lm-lv', '1', 300)
        pick(t, '#lm-sel', '1-2-1')
        g = g_of(t, 'IE')
        ck('IE: eski sana tanlansa daraja saqlandi, joriy modul o‘zgarmadi', g.get('level') == 'Elementary' and g['module'] == '2-modul' and g['part'] == 'a/b', g)
        s = open_page(c, 'student', 'p4')
        ck('IE o‘quvchi: 1 a/b, 1 c/d, 2 a/b', opened(s) == '1a 1c 2a', opened(s))
        s.close()

        # ---------- Individual Rus o'zgarmagan
        group(t, 'IR', 'Davomat')
        ck('Individual Rus: ingliz tili darajalari so‘ralmaydi', t.locator('#lm-lv').count() == 0 and 'Daraja tanlanmagan' not in t.locator('.tc-modline').inner_text(), t.locator('.tc-modline').inner_text())
        ck('ustoz: JS xato yo‘q', not t.errs, t.errs)
        c.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
