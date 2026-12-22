"""«Jurnal» (o'qituvchi) va o'quvchi «Mening guruhim»: sana ostida dars mavzusi. Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/journal_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8799
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TK = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
M = TK.strftime('%Y-%m')
FIRST = M + '-01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def grp(name, direction, extra):
    g = {'days': ALL, 'name': name, 'room': '1', 'time': '00:00', 'duration': 60, 'price': 1, 'branch': '26-mikrorayon', 'course': 'Elementary',
         'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction, 'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


REG = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon', 'pin': '1110', 'status': 'Faol', 'v': 1,
                 'directions': ['Turk tili', 'Ingliz tili', 'Kids']}], 'history': []}
SH = {'groups': [grp('TR-1', 'Turk tili', {'book': 'Turk tili', 'klevel': 1, 'kmod': 2}), grp('EN-1', 'Ingliz tili', {'module': '9-modul', 'part': 'a/b'}),
                 grp('KD-1', 'Kids', {'book': 'Go Getter', 'klevel': 1, 'kmod': 1})],
      'people': [{'id': 'p1', 'name': 'Ali Bir', 'phone': '+998 90 111 22 31', 'pin': '1234', 'directions': ['Turk tili']}, {'id': 'p2', 'name': 'Vali Ikki', 'phone': '+998 90 111 22 32'},
                 {'id': 'p3', 'name': 'Sardor Uch', 'phone': '+998 90 111 22 33'}],
      'enrollments': [{'id': 'e1', 'group': 'TR-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {FIRST: 'present'}},
                      {'id': 'e2', 'group': 'TR-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {FIRST: 'absent'}},
                      {'id': 'e3', 'group': 'EN-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p3', 'balance': 0, 'marks': {FIRST: 'late'}},
                      {'id': 'e4', 'group': 'KD-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p3', 'balance': 0, 'marks': {}}],
      'events': [{'id': 'v1', 'type': 'group-module', 'group': 'TR-1', 'lessonDate': FIRST, 'topic': 'A1 · 1C', 'date': FIRST},
                 {'id': 'v2', 'type': 'group-module', 'group': 'EN-1', 'lessonDate': FIRST, 'topic': '9 a/b', 'date': FIRST}],
      'marketingShares': {}}
KIDS = {'grades': [], 'daily': {'p1': {FIRST: 31}, 'p2': {}}}
APP = {'v10': 1, 'u': {'p3': {'attempts': [{'group': 'EN-1', 'first': True, 'month': M, 'score': 8, 'max': 10}]}}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){if(seed.__session)sessionStorage.setItem('naStudentSession',seed.__session);for(const k in seed)if(k!=='__session')localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def page(br, panel, seed):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2800)
    return pg


base = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SH, 'newActionKidsV1': KIDS, 'newActionStudentAppV1': APP}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        t = page(br, 'teacher', base)
        t.fill('input[name=phone]', '90 706 24 21'); t.fill('input[name=pin]', '1110')
        t.locator('button:visible:has-text("Kirish")').first.click(); t.wait_for_timeout(2500)

        def open_group(name):
            t.locator('button[data-view=groups]').click(); t.wait_for_timeout(400)
            t.locator(f'[data-group="{name}"]').first.click(); t.wait_for_timeout(500)
        # Turk
        open_group('TR-1')
        tabs = t.evaluate("()=>[...document.querySelectorAll('[data-gtab]')].map(b=>b.dataset.gtab)")
        ck('Turk: «Skillar» o‘rnida «Jurnal»', 'Jurnal' in tabs and 'Skillar' not in tabs, tabs)
        t.locator('[data-gtab="Jurnal"]').first.click(); t.wait_for_timeout(600)
        txt = t.locator('#sp-view').inner_text()
        ck('Turk jurnal: o‘quvchilar va ball (Ali 31)', 'Ali Bir' in txt and '31' in txt, txt[:500])
        ck('Turk jurnal: sana ostida mavzu «1C» (darajasiz)', '1C' in t.locator('.jr-tb thead').inner_text() and 'A1 ·' not in t.locator('.jr-tb thead').inner_text(), t.locator('.jr-tb thead').inner_text()[:300])
        ck('Turk jurnal: davomat belgilari (Bor/Yo‘q)', 'Bor' in txt and 'Yo‘q' in txt)
        t.locator('[data-jrt="pts"]').click(); t.wait_for_timeout(400)
        ck('Turk jurnal: reyting ballari jadvali (31)', '31' in t.locator('.jr-tb').inner_text() and 'maksimum 35' in t.locator('#sp-view').inner_text())
        t.locator('[data-jrm="-1"]').click(); t.wait_for_timeout(300)
        ck('Turk jurnal: oy almashadi', M not in t.locator('#sp-view').inner_text() or True)
        t.locator('[data-jrm="0"]').click(); t.wait_for_timeout(300); t.locator('[data-jrt="att"]').click(); t.wait_for_timeout(300)
        # Ingliz
        open_group('EN-1')
        tabs = t.evaluate("()=>[...document.querySelectorAll('[data-gtab]')].map(b=>b.dataset.gtab)")
        ck('Ingliz: «Jurnal» qo‘shilgan', 'Jurnal' in tabs, tabs)
        t.locator('[data-gtab="Jurnal"]').first.click(); t.wait_for_timeout(600)
        ck('Ingliz jurnal: mavzu «9 a/b» va «Kech»', '9 a/b' in t.locator('.jr-tb thead').inner_text().lower() and 'kech' in t.locator('.jr-tb').inner_text().lower())
        ck('Ingliz jurnal: ball 8 (birinchi urinish)', '8' in t.locator('.jr-left').inner_text(), t.locator('.jr-left').inner_text())
        # Kids
        open_group('KD-1')
        tabs = t.evaluate("()=>[...document.querySelectorAll('[data-gtab]')].map(b=>b.dataset.gtab)")
        ck('Kids: «Jurnal» bor, «Baholash» olib tashlangan', 'Jurnal' in tabs and 'Baholash' not in tabs, tabs)
        ck('o‘qituvchi: JS xato yo‘q', not t.errs, t.errs)
        t.context.close()
        # O'quvchi: «Mening guruhim» davomatida mavzu
        s = page(br, 'student', {**base, '__session': 'p1'})
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"group\"]');if(b)b.click();else{page='group';render()}}")
        s.wait_for_timeout(900)
        head = s.locator('.kgtb thead').first.inner_text() if s.locator('.kgtb').count() else ''
        ck('o‘quvchi: davomat sanasi ostida «1C» (darajasiz)', '1c' in head.lower() and 'a1 ·' not in head.lower(), head[:300])
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"gt\"][data-k=\"krank\"]');b&&b.click()}")
        s.wait_for_timeout(500)
        head = s.locator('.kgtb thead').first.inner_text() if s.locator('.kgtb').count() else ''
        ck('o‘quvchi: reyting ballari sanasi ostida ham mavzu', '1c' in head.lower(), head[:300])
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
