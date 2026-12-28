"""Guruh → «Reyting ballari», «Ball» ustuni va o‘quvchi profilidagi reyting haqiqiy ballardan (student-points.js, qoida = rating_rows).
python3 tests/rating/group_points_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8803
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


def newpage(br, sd, url, w=1500, now=None):
    ctx = br.new_context(viewport={'width': w, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    if now: pg.clock.set_fixed_time(now)
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(sd))
    pg.goto(f'http://127.0.0.1:{PORT}/{url}')
    pg.wait_for_timeout(2500)
    return pg


NOW = '2026-12-28T10:00:00+05:00'
def at(d, sec, sc, first=True, g='EN-1', **k): return {'id': d + sec, 'at': d, 'sec': sec, 'mod': 3, 'max': k.pop('max', 10), 'score': sc, 'first': first, 'group': g, 'month': d[:7], **k}
def data(sid):
    s = seed(sid); sh = s['newActionDirectorSharedV1']
    base = sh['groups'][0]
    for g in sh['groups']: g['startDate'] = '2026-11-01'; g['days'] = ['mon', 'wed', 'fri']
    sh['groups'] += [{**base, 'name': 'TB-1', 'course': 'Multilevel Turbo'}, {**base, 'name': 'IE-1', 'course': 'IELTS'}]
    e = lambda i, p, g: {'id': i, 'group': g, 'joined': '2026-11-01', 'status': 'Faol', 'personId': p, 'balance': 0, 'marks': {}}
    sh['enrollments'] = [e('e1', 'p1', 'EN-1'), e('e2', 'p2', 'EN-1'), e('e3', 'p1', 'TB-1'), e('e4', 'p1', 'IE-1'), e('e5', 'p2', 'KD-1')]
    s['newActionStudentAppV1'] = {'u': {'p1': {'attempts': [at('2026-12-21T09:00:00Z', 'Grammar 1', 4), at('2026-12-21T10:00:00Z', 'Grammar 1', 5, False), at('2026-12-21T10:30:00Z', 'Reading', 7.5),
        at('2026-12-21T20:00:00Z', 'Writing', 0, workId='w1'), at('2026-11-20T10:00:00Z', 'Reading', 9), at('2026-12-23T10:00:00Z', 'Reading', 9, True, 'TB-1')]}}}
    s['newActionStudentWorksV1'] = {'items': [{'id': 'w1', 'score': 12}]}
    s['newActionStudentOutcomesV1'] = {'examRating': [{'id': 'L', 'lesson': True, 'studentId': 'p1', 'group': 'IE-1', 'date': '2026-12-23', 'pts': 27}, {'examId': 'x', 'studentId': 'p1', 'group': 'EN-1', 'date': '2026-12-25', 'pts': 40}]}
    s['newActionKidsV1'] = {'daily': {'p2': {'2026-12-23': 30, '2026-12-25': '5'}}}
    return s
CELLS = """()=>{const h=[...document.querySelectorAll('.gp-rating-table thead th')].slice(2).map(x=>x.firstChild.textContent.trim());
 return Object.fromEntries([...document.querySelectorAll('[data-rating-pid]')].map(r=>[r.dataset.ratingPid,{t:+r.querySelector('[data-rating-total]').textContent,d:Object.fromEntries([...r.cells].slice(2).map((c,i)=>[h[i],c.querySelector('.gp-daily-score')?.textContent]).filter(x=>x[1]))}]))}"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = newpage(br, data(sid), panel + '.html', 1400, NOW)
            def op(g):
                pg.evaluate("n=>{document.dispatchEvent(new CustomEvent('director:group-open',{detail:{name:n,branch:'21-mikrorayon'}}));showDirectorView('groupProfile')}", g); pg.wait_for_timeout(400)
                pg.evaluate("[...document.querySelectorAll('#view-groupProfile [data-tab=rating]')][0].click()"); pg.wait_for_timeout(300); return pg.evaluate(CELLS)
            c = op('EN-1')
            ck(panel + ': ingliz — kunlar va jami', c == {'p1': {'t': 56.5, 'd': {'21 dek': '11.5', '22 dek': '10', '25 dek': '35'}}, 'p2': {'t': 0, 'd': {}}}, c)
            t = pg.inner_text('#view-groupProfile')
            ck(panel + ': nechta ishlagan, «Ball» ustuni', pg.get_attribute('[data-rating-did]', 'data-rating-did') == '1/2' and pg.inner_text('.gp-student-points >> nth=0') == '56.5' and 'namuna' not in t, t)
            if os.environ.get('SHOTS'): pg.screenshot(path=f"{os.environ['SHOTS']}/rt_{panel}.png")
            ck(panel + ': keyingi oy yopiq', pg.is_disabled('[data-rating-month=next]'))
            pg.click('[data-rating-month=prev]'); pg.wait_for_timeout(300); c = pg.evaluate(CELLS)
            ck(panel + ': noyabr', c['p1'] == {'t': 9, 'd': {'20 noy': '9'}}, c)
            c = op('TB-1'); ck(panel + ': Turbo 2 ga bo‘linadi', c['p1'] == {'t': 4.5, 'd': {'23 dek': '4.5'}}, c)
            c = op('IE-1'); ck(panel + ': IELTS dars bali', c['p1'] == {'t': 27, 'd': {'23 dek': '27'}}, c)
            c = op('KD-1'); ck(panel + ': Kids ustoz bali', c['p2'] == {'t': 35, 'd': {'23 dek': '30', '25 dek': '5'}}, c)
            # yangi natija kelsa jadval o'zi yangilanadi
            op('EN-1'); pg.evaluate("()=>{const k='newActionStudentAppV1',v=JSON.parse(localStorage.getItem(k));v.u.p2={attempts:[{id:'n',at:'2026-12-28T04:00:00Z',sec:'Reading',mod:3,max:10,score:8,first:true,group:'EN-1',month:'2026-12'}]};localStorage.setItem(k,JSON.stringify(v));window.dispatchEvent(new StorageEvent('storage',{key:k}))}"); pg.wait_for_timeout(300)
            ck(panel + ': jonli yangilanadi', pg.evaluate(CELLS)['p2']['t'] == 8, pg.evaluate(CELLS))
            pg.evaluate("document.dispatchEvent(new CustomEvent('director:student-open',{detail:{id:'e1'}}))"); pg.wait_for_timeout(400)
            pg.evaluate("[...document.querySelectorAll('#view-groupProfile [data-profile-tab=rating],#view-groupProfile [data-sx-tab=rating]')][0].click()"); pg.wait_for_timeout(300)
            t = pg.inner_text('#view-groupProfile')
            ck(panel + ': profil — jami va mashqlar', '3-modul Grammar 1: 4' in t and '+11.5' in t and 'Imtihon kuni: 35' in t and 'namuna' not in t, t[-1500:])
            if os.environ.get('SHOTS'): pg.screenshot(path=f"{os.environ['SHOTS']}/rtp_{panel}.png", full_page=True)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
