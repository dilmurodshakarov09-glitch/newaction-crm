"""Onlayn reyting (2026-12-21): reyting ochiq turganda public.rating_stamp() har 10 s (o‘quvchi) / 15 s (o‘qituvchi) so‘raladi;
o‘zgarsa reyting darhol qayta olinadi. O‘quvchining o‘z bali (ingliz tili) server hali olmagan bo‘lsa ham darhol ko‘rinadi.
Soxta bulut (NACloud stub), soxta vaqt. Ishga tushirish:  python3 tests/rating/live_board_test.py"""
import datetime
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8786
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
M = '2026-12'  # soxta vaqt: 2027-01 dan ball boshqa qoidada (lesson_ball_test.py), bu test ro‘yxat va jonli yangilanishni tekshiradi
NOW = datetime.datetime(2026, 12, 20, 7, tzinfo=datetime.timezone.utc)
FIRST = M + '-01'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def grp(name, direction, br, teacher, tid):
    return {'days': ['mon', 'wed', 'fri'], 'name': name, 'room': '1', 'time': '10:00', 'price': 1, 'branch': br, 'course': 'A1', 'status': 'Faol',
            'teacher': teacher, 'teacherId': tid, 'capacity': 12, 'direction': direction, 'startDate': FIRST, 'endDate': '2027-10-06', 'book': direction, 'klevel': 1, 'kmod': 1}


REG = {'list': [{'id': 'T-1', 'name': 'Indira hoca', 'role': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon', 'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Turk tili']},
                {'id': 'T-2', 'name': 'Miss Alfiya', 'role': 'O‘qituvchi', 'phone': '+998 90 706 24 22', 'branch': '26-mikrorayon', 'pin': '1111', 'status': 'Faol', 'v': 1}], 'history': []}
SHARED = {'groups': [grp('T1', 'Turk tili', '26-mikrorayon', 'Indira hoca', 'T-1'), grp('E1', 'Ingliz tili', '26-mikrorayon', 'Miss Alfiya', 'T-2'),
                     grp('X9', 'Ingliz tili', '21-mikrorayon', 'Miss Boshqa', 'T-9')],
          'people': [{'id': 'p1', 'name': 'Bekzod Rahmonov', 'phone': '+998 90 555 13 12', 'pin': '1234', 'directions': ['Turk tili']},
                     {'id': 'p2', 'name': 'Nilufar T', 'phone': '+998 90 555 13 13'}, {'id': 'p3', 'name': 'Aziz E', 'phone': '+998 90 555 13 14'}],
          'enrollments': [{'id': 'e1', 'group': 'T1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}},
                          {'id': 'e2', 'group': 'T1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {}},
                          {'id': 'e3', 'group': 'E1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p3', 'balance': 0, 'marks': {}}],
          'events': [], 'marketingShares': {}}
BOARD = [{'name': 'Uzoq Filial', 'group': 'X9', 'branch': '21-mikrorayon', 'teacher': 'Miss Boshqa', 'dir': 'Ingliz tili', 'pts': 70, 'me': False},
         {'name': 'Aziz E', 'group': 'E1', 'branch': '26-mikrorayon', 'teacher': 'Miss Alfiya', 'dir': 'Ingliz tili', 'pts': 41, 'me': False},
         {'name': 'Bekzod Rahmonov', 'group': 'T1', 'branch': '26-mikrorayon', 'teacher': 'Indira hoca', 'dir': 'Turk tili', 'pts': 35, 'me': True},
         {'name': 'Nilufar T', 'group': 'T1', 'branch': '26-mikrorayon', 'teacher': 'Indira hoca', 'dir': 'Turk tili', 'pts': 30, 'me': False}]
STUB = """(rows)=>{window.__board=rows;window.__stamp='s1';window.__calls={board:0,stamp:0};window.NACloud={available:()=>true,client:()=>({rpc:async(fn,a)=>{if(fn==='rating_stamp'){window.__calls.stamp++;return {data:window.__stamp,error:null}}window.__calls.board++;return {data:JSON.parse(JSON.stringify(window.__board)),error:null}},auth:{getSession:async()=>({data:{session:null}})}}),profile:async()=>null}}"""


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){if(seed.__session)sessionStorage.setItem('naStudentSession',seed.__session);for(const k in seed)if(k!=='__session')localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def mk(br, panel, seed, w=390):
    ctx = br.new_context(viewport={'width': w, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.clock.install(time=NOW)
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(3000)
    return pg


def board(aziz, me=False, nil=30):
    return [{'name': 'Uzoq Filial', 'group': 'X9', 'branch': '21-mikrorayon', 'teacher': 'Miss Boshqa', 'dir': 'Ingliz tili', 'pts': 70, 'me': False},
            {'name': 'Aziz E', 'group': 'E1', 'branch': '26-mikrorayon', 'teacher': 'Miss Alfiya', 'dir': 'Ingliz tili', 'pts': aziz, 'me': me},
            {'name': 'Bekzod Rahmonov', 'group': 'T1', 'branch': '26-mikrorayon', 'teacher': 'Indira hoca', 'dir': 'Turk tili', 'pts': 35, 'me': False},
            {'name': 'Nilufar T', 'group': 'T1', 'branch': '26-mikrorayon', 'teacher': 'Indira hoca', 'dir': 'Turk tili', 'pts': nil, 'me': False}]


def tick(pg, ms):
    pg.clock.run_for(ms)
    pg.wait_for_timeout(600)


base = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SHARED,
        'newActionKidsV1': {'grades': [], 'daily': {'p1': {FIRST: 33}, 'p2': {FIRST: 12}}},
        'newActionStudentAppV1': {'v10': 1, 'u': {'p3': {'attempts': [{'group': 'E1', 'first': True, 'month': M, 'score': 9, 'max': 10}]}}}}

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        s = mk(br, 'student', {**base, '__session': 'p3'})
        s.evaluate(STUB, board(41, me=True))
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"rank\"]');if(b)b.click()}")
        s.wait_for_timeout(1200)
        txt = s.locator('body').inner_text()
        ck('o‘quvchi: reyting 41 va «Jonli reyting» belgisi', 'Aziz E' in txt and '41' in txt and 'Jonli reyting' in txt, txt[:500])
        tick(s, 11000)
        b0 = s.evaluate('()=>window.__calls.board')
        ck('o‘quvchi: har 10 s tekshiruv (rating_stamp) yuboriladi', s.evaluate('()=>window.__calls.stamp') >= 1)
        s.evaluate("()=>{window.__board[1].pts=50}")
        tick(s, 11000)
        ck('o‘quvchi: ma’lumot o‘zgarmasa reyting qayta yuklanmaydi', s.evaluate('()=>window.__calls.board') == b0, (b0, s.evaluate('()=>window.__calls')))
        s.evaluate("()=>{window.__stamp='s2'}")
        tick(s, 11000)
        txt = s.locator('body').inner_text()
        ck('o‘quvchi: o‘zgarish ~10 s ichida ko‘rindi (50)', '50' in txt and s.evaluate('()=>window.__calls.board') > b0, txt[:500])
        # server hali olmagan o'z bali: mahalliy birinchi urinish (9) serverdagi 5 dan katta
        s.evaluate("()=>{window.__board[1].pts=5;window.__stamp='s3'}")
        tick(s, 11000)
        txt = s.locator('body').inner_text()
        ck('o‘quvchi: o‘z bali darhol (mahalliy 9, server hali 5)', 'Aziz E · siz' in txt and '9' in txt.split('Aziz E · siz')[1][:40], txt[:600])
        # boshqa tabda ochilmaydi (sahifa yashirin bo'lsa so'rov yo'q)
        st0 = s.evaluate('()=>window.__calls.stamp')
        s.evaluate("()=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>true})}")
        tick(s, 21000)
        ck('o‘quvchi: sahifa yashirin bo‘lsa so‘rov yuborilmaydi', s.evaluate('()=>window.__calls.stamp') == st0)
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        t = mk(br, 'teacher', base)
        t.fill('input[name=phone]', '90 706 24 21')
        t.fill('input[name=pin]', '1110')
        t.locator('button:visible:has-text("Kirish")').first.click()
        t.wait_for_timeout(2500)
        t.evaluate(STUB, board(41))
        t.locator('button[data-view=more]').click(); t.wait_for_timeout(400)
        t.locator('[data-go=rank]').first.click(); t.wait_for_timeout(1200)
        t.locator('[data-rank="center"]').first.click(); t.wait_for_timeout(500)
        tick(t, 16000)
        t.evaluate("()=>{window.__board[3].pts=66;window.__stamp='t2'}")
        tick(t, 16000)
        txt = t.locator('#sp-view').inner_text()
        ck('o‘qituvchi: reyting ~15 s ichida yangilandi (Nilufar 66 ikkinchi)', '66' in txt and txt.find('Uzoq Filial') < txt.find('Nilufar') < txt.find('Aziz'), txt[:600])
        ck('o‘qituvchi: JS xato yo‘q', not t.errs, t.errs)
        t.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
