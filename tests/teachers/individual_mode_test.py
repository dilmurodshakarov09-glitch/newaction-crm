"""Individual guruhda ustoz guruh boshida usul tanlaydi (Dilmurod, 2026-12-28): daraja bo‘yicha yoki mavzuni o‘zi yozadi (IELTS kabi).
python3 tests/teachers/individual_mode_test.py"""
import datetime, json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8814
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


G = 'IE'
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        c = ctx_new(br); t = open_page(c, 'teacher'); group(t, G, 'Davomat')
        ck('boshida ikki usul: daraja va «o‘zim yozaman»', t.locator('#lm-lv').count() == 1 and t.locator('[data-indmode=free]').count() == 1)
        if os.environ.get('SHOTS'): t.locator('.lm-pick').screenshot(path=os.environ['SHOTS'] + '/ind1.png')
        t.click('[data-indmode=free]'); t.wait_for_timeout(300); ck('avval tasdiq so‘raydi', not g_of(t, G).get('level'))
        t.click('[data-indok]'); t.wait_for_timeout(500)
        ck('erkin usul: mavzu yozish oynasi, daraja yo‘q', t.locator('#adv-topic').count() == 1 and t.locator('#lm-lv').count() == 0 and g_of(t, G)['level'] == 'Erkin mavzu', g_of(t, G))
        t.click('[data-indmode=lv]'); t.wait_for_timeout(400); ck('mavzu yozilguncha qaytarish mumkin', t.locator('#lm-lv').count() == 1 and g_of(t, G)['level'] == '')
        t.click('[data-indmode=free]'); t.click('[data-indok]'); t.wait_for_timeout(400)
        t.click('[data-advsave]'); t.wait_for_timeout(300); ck('mavzusiz davomat ochilmaydi', t.locator('[data-mark]').count() == 0)
        t.fill('#adv-topic', 'Speaking: Travel'); t.click('[data-advsave]'); t.wait_for_timeout(500)
        ck('mavzu saqlandi, davomat ochildi', g_of(t, G)['module'] == 'Speaking: Travel' and t.locator('[data-mark]').count() == 3, g_of(t, G))
        ck('sarlavhada mavzu', 'Speaking: Travel' in t.locator('.tc-modline').inner_text() and 'Erkin' not in t.locator('.tc-modline').inner_text(), t.locator('.tc-modline').inner_text())
        t.locator('[data-mark]').first.click(); t.wait_for_timeout(400)
        t.locator('[data-gtab="Modul"]').first.click(); t.wait_for_timeout(400)
        ck('dars boshlangach usul qulf', t.locator('[data-indmode]').count() == 0 and t.locator('#mod-lv').count() == 0)
        t.locator('[data-gtab="Reyting ballari"]').first.click(); t.wait_for_timeout(400)
        inp = t.locator('input[data-av]:not([disabled])'); ck('har darsga 0–35 ball katagi', inp.count() >= 1, body(t)[:500])
        if inp.count(): inp.last.fill('28'); t.locator('[data-avbox] button', has_text='aqlash').first.click(); t.wait_for_timeout(500)
        r = t.evaluate("()=>(JSON.parse(localStorage.getItem('newActionStudentOutcomesV1')||'{}').examRating||[])"); ck('ball saqlandi', [x['pts'] for x in r] == [28] and r[0]['group'] == G, r)
        ck('ustoz: JS xato yo‘q', not t.errs, t.errs)
        s = open_page(c, 'student', 'p4'); nav(s, 'home'); v = s.locator('#v').inner_text()
        ck('o‘quvchi: mavzu ko‘rinadi, «daraja tanlanmagan» yo‘q', 'Speaking: Travel' in v and 'darajasini hali' not in v and 'Erkin mavzu' not in v, v[:500])
        ck('o‘quvchi: modullar ochilmaydi', opened(s) == '', opened(s))
        nav(s, 'results'); v = s.locator('#v').inner_text(); ck('o‘quvchi: ustoz qo‘ygan ball', '28' in v and 'Speaking: Travel' in v, v[:900])
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs); s.close()
        # daraja tanlagan guruh
        group(t, 'IN', 'Davomat'); pick(t, '#lm-lv', '1', 300); pick(t, '#lm-sel', '4-2-1'); t.locator('[data-gtab="Modul"]').first.click(); t.wait_for_timeout(400)
        ck('daraja usuli: dars tanlangach qulf, platforma darslari', t.locator('[data-indmode]').count() == 0 and g_of(t, 'IN')['level'] == 'Elementary', g_of(t, 'IN'))
        s = open_page(c, 'student', 'p1'); ck('daraja usuli: o‘quvchida modullar ochiq', opened(s) == '1a 1c 2a 2c 3a 3c 4a 4c', opened(s)); s.close()
        # oldin majburan daraja tanlagan guruh: bir marta tanlash imkoni
        group(t, 'IL', 'Modul'); ck('oldin tanlagan guruhda ham usulni bir marta tanlash bor', t.locator('[data-indmode=free]').count() == 1)
        group(t, 'IR', 'Davomat'); ck('Individual Rus o‘zgarmagan', t.locator('[data-indmode]').count() == 0)
        ck('ustoz: JS xato yo‘q (oxiri)', not t.errs, t.errs)
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
