"""Darsni ko'chirish (guruh sahifasi, «📅 Darsni ko'chirish»): direktor, filial menejeri va admin ko'chira oladi va bekor qila oladi;
davomat belgilari birga ko'chadi, tarixda kim ko'chirgani yoziladi. Soxta ma'lumot. python3 tests/teachers/move_lesson_test.py"""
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


D = lambda n: (TK + datetime.timedelta(days=n)).strftime('%Y-%m-%d')
WK = lambda n: ALL[(TK + datetime.timedelta(days=n)).weekday()]
SHOT = os.environ.get('SHOTS')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            for w in (1500, 390):
                sd = seed(sid, en_marks_today=True)
                for g in sd['newActionDirectorSharedV1']['groups']:
                    g['days'] = [d for d in ALL if d != WK(1)]; g['startDate'] = D(-20)
                    if g['name'] == 'KD-1': g['time'] = '05:00'
                pg = newpage(br, sd, panel + '.html', w); tag = f'{panel} {w}px'
                pg.evaluate("n=>{document.dispatchEvent(new CustomEvent('director:group-open',{detail:{name:n,course:'Elementary'}}));showDirectorView('groupProfile')}", 'EN-1')
                pg.wait_for_timeout(900)
                b = pg.locator('#view-groupProfile [data-move-lesson]')
                ok = b.count() == 1 and b.is_visible(); ck(tag + ': tugma ko‘rinadi', ok)
                if SHOT: pg.screenshot(path=f'{SHOT}/mv_{panel}_{w}.png')
                if not ok: pg.context.close(); continue
                b.click(); pg.wait_for_timeout(400)
                dl = pg.locator('dialog[open]').last
                dl.locator('[name=from]').fill(TODAY); dl.locator('[name=to]').fill(D(1)); dl.locator('[name=reason]').fill('Ustoz kasal')
                if SHOT: pg.screenshot(path=f'{SHOT}/mvd_{panel}_{w}.png')
                dl.locator('button[type=submit],button:not([type])').last.click(); pg.wait_for_timeout(700)
                rd = lambda: pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))")
                d = rd(); g = d['groups'][0]; e = d['enrollments'][0]; ev = [x for x in d['events'] if x['type'] == 'lesson-move']
                ck(tag + ': dars ko‘chdi', [(m['from'], m['to']) for m in g.get('moves', [])] == [(TODAY, D(1))], [g.get('moves'), pg.locator('dialog[open]').all_inner_texts()])
                ck(tag + ': davomat belgisi birga ko‘chdi', e['marks'].get(D(1)) == 'present' and TODAY not in e['marks'], e['marks'])
                ck(tag + ': tarixda kim ko‘chirgani bor', len(ev) == 1 and 'Test' in ev[0]['actor'], ev)
                b.click(); pg.wait_for_timeout(400); dl = pg.locator('dialog[open]').last
                dl.locator('[name=undo]').select_option('0'); dl.locator('button[type=submit],button:not([type])').last.click(); pg.wait_for_timeout(700)
                d = rd(); ck(tag + ': bekor qilindi', d['groups'][0].get('moves') == [] and d['enrollments'][0]['marks'].get(TODAY) == 'present', d['groups'][0].get('moves'))
                ck(tag + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
