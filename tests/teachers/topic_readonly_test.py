"""Dars mavzusi (modul) faqat o'qituvchida tanlanadi: director/manager/admin guruh davomatida «Mavzu» qatori faqat ko'rsatadi
(barcha yo'nalishlar, «＋»/tahrirlash yo'q, tanlanmagan bo'lsa «—»). O'qituvchi: admin davomatni avval belgilagan bo'lsa ham
modul tanlashi shart (2026-12-19 dan oldingi eski darslar bundan mustasno). Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/topic_readonly_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8797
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


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = newpage(br, seed(sid), panel + '.html')
            for g, tp in [('EN-1', '3 a/b'), ('KD-1', 'Go Getter 1 · 2-modul')]:
                pg.evaluate("n=>{document.dispatchEvent(new CustomEvent('director:group-open',{detail:{name:n,course:'Elementary'}}));showDirectorView('groupProfile')}", g)
                pg.wait_for_timeout(900)
                pg.locator('[data-tab="attendance"]').first.click()
                pg.wait_for_timeout(700)
                row = pg.locator('.gp-attendance thead tr').nth(1)
                txt = row.inner_text() if row.count() else ''
                ck(f'{panel} {g}: o‘qituvchi tanlagan mavzu ko‘rinadi', tp in txt, txt[:300])
                ck(f'{panel} {g}: mavzu kiritish tugmasi yo‘q', pg.locator('[data-topic-edit], .gp-topic-btn').count() == 0)
                ck(f'{panel} {g}: tanlanmagan dars «—»', pg.locator('.gp-attendance .gp-topic-none').count() >= 1)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()

        def teacher(sd):
            pg = newpage(br, sd, 'teacher.html', 390)
            if pg.locator('input[name=phone]').first.is_visible():
                pg.fill('input[name=phone]', '90 706 24 21')
                pg.fill('input[name=pin]', '1110')
                pg.locator('button:visible:has-text("Kirish")').first.click()
                pg.wait_for_timeout(2500)
            pg.locator('button[data-view=groups]').click(); pg.wait_for_timeout(500)
            pg.locator('[data-group="EN-1"]').first.click(); pg.wait_for_timeout(600)
            pg.locator('[data-gtab="Davomat"]').first.click(); pg.wait_for_timeout(600)
            return pg

        # admin bugun davomatni mavzusiz belgilagan — o'qituvchidan baribir modul so'raladi
        pg = teacher(seed(None, en_marks_today=True))
        ck('O‘qituvchi: admin belgilagan bo‘lsa ham modul tanlash so‘raladi', pg.locator('#lm-sel').count() == 1 and pg.locator('[data-mark]').count() == 0)
        pg.select_option('#lm-sel', '4-1'); pg.wait_for_timeout(700)
        d = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))")
        ev = [e for e in d['events'] if e.get('type') == 'group-module' and e.get('lessonDate') == TODAY]
        ck('O‘qituvchi: tanlangach mavzu saqlandi va davomat ochildi', ev and ev[-1].get('topic') == '4 a/b' and pg.locator('[data-mark]').count() >= 1, ev)
        ck('O‘qituvchi: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
