"""Direktor bosh sahifasi: filial kartasi bosilganda bo'lim o'sha filial bilan ochiladi (Lidlar, O'quvchilar, Moliya, Filial sahifasi).
python3 tests/director/branch_card_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8793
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
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 60, 'price': 480000, 'branch': '26-mikrorayon',
         'course': 'Elementary', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction,
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def seed(sid, en_marks_today=False, old=None):
    reg = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon', '9007'),
                    staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon', '9008'),
                    staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'),
                    staff('T-1', 'Test Ustoz', 'O‘qituvchi', '+998 90 706 24 21', '26-mikrorayon', '1110')], 'history': []}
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


def data():
    s = seed('D-001')
    d = s['newActionDirectorSharedV1']; g = dict(d['groups'][0]); g.update(name='YB-1', branch='21-mikrorayon'); d['groups'].append(g)
    d['people'].append({'id': 'p9', 'name': 'Yigirmabir Oquvchi', 'phone': '+998 90 111 99 99'})
    d['enrollments'].append({'id': 'e9', 'group': 'YB-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p9', 'balance': 0, 'marks': {}})
    for i, st in enumerate(('Muzlatilgan', 'Sinov', 'Arxiv', 'Faol')):
        d['people'].append({'id': f'q{i}', 'name': f'Holat {i}', 'phone': f'+998 90 222 00 0{i}'})
        d['enrollments'].append({'id': f'qe{i}', 'group': 'YB-1', 'joined': FIRST, 'activatedAt': FIRST, 'status': st, 'personId': f'q{i}', 'balance': 0, 'marks': {}, **({'left': FIRST} if st == 'Arxiv' else {})})
    return s
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        pg = newpage(br, data(), 'director.html')
        home = lambda: (pg.evaluate("showDirectorView('home')"), pg.wait_for_timeout(300))
        act = lambda: pg.evaluate("document.querySelector('.view-section.active')?.id")
        for b in ('21-mikrorayon', '26-mikrorayon', '21-mikrorayon'):
            card = pg.locator('#director-home .branch', has=pg.locator('h2', has_text=b))
            card.locator('a[href^="#leads"]').click(); pg.wait_for_timeout(400)
            ck(b + ': lidlar shu filialda', act() == 'view-leads' and pg.input_value('#lead-branch') == b, pg.input_value('#lead-branch')); home()
            card.locator('a[href^="#students"]').click(); pg.wait_for_timeout(400); x = pg.inner_text('#sd-body')
            ck(b + ': o‘quvchilar shu filialda', act() == 'view-students' and pg.input_value('#sd-branch') == b and ('Yigirmabir' in x) == (b[:2] == '21') and ('Oquvchi Bir' in x) == (b[:2] == '26'), x[:300]); home()
            card.locator('a.daily-revenue').click(); pg.wait_for_timeout(500)
            ck(b + ': tushum → Moliya shu filialda', act() == 'view-finance' and pg.input_value('#fin-branch') == b, act()); home()
            card.locator('.open-branch').click(); pg.wait_for_timeout(300)
            n = pg.inner_text('#branch-student-count')
            ck(b + ': filial sahifasida haqiqiy son', n == card.locator('.metric strong').first.text_content() and n not in ('438', '374'), n)
            for v, sel in (('students', '#sd-branch'), ('leads', '#lead-branch'), ('finance', '#fin-branch')):
                pg.locator(f'#view-branch .view-actions [data-view="{v}"]').click(); pg.wait_for_timeout(400)
                ck(f'{b}: filial sahifasidan {v}', act() == 'view-' + v and pg.input_value(sel) == b, (act(), pg.input_value(sel))); home()
                card.locator('.open-branch').click(); pg.wait_for_timeout(300)
            home()
        # kartada faqat hozir faol (Yigirmabir + Holat 3), oylik son (grafik) — ketgan va muzlatilgan bilan
        c21 = pg.locator('#director-home .branch', has=pg.locator('h2', has_text='21-mikrorayon')); m = c21.locator('.metric').first
        ck('kartada faqat faol o‘quvchilar', m.locator('strong').text_content() == '2' and m.locator('em').text_content() == 'hozir faol', m.inner_text())
        ck('oylik hisob o‘zgarmagan', pg.evaluate("NA_STATS.students('21-mikrorayon',NA_STATS.months(1)[0])") == 4)
        for f in ('manager', 'admin'):
            t = open(f + '.html', encoding='utf8').read(); ck(f + ' kartasi ham faol sondan', 'nw?NA_STATS.active(branch)' in t)
        ck('JS xato yo‘q', not pg.errs, pg.errs)
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
