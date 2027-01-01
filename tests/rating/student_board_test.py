"""Umumiy o'quvchilar reytingi (public.rating_board) — o'quvchi va o'qituvchi panellari. Soxta ma'lumot, bulut soxta (NACloud stub).
Ishga tushirish:  python3 tests/rating/student_board_test.py
Tekshiriladi: server qatorlari Guruh/Filial/Markaz bo'yicha to'g'ri ajratiladi, o'z qatori «siz», haqiqiy rejimda soxta (namunaviy)
ball yo'q, server bo'lmasa o'qituvchi paneli shu qoida bo'yicha mahalliy hisoblaydi."""
import datetime
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8797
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
STUB = "(rows)=>{window.__rbCalls=0;window.NACloud={available:()=>true,client:()=>({rpc:async(fn,a)=>{window.__rbCalls++;return {data:rows,error:null}},auth:{getSession:async()=>({data:{session:null}})}}),profile:async()=>null}}"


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


base = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SHARED,
        'newActionKidsV1': {'grades': [], 'daily': {'p1': {FIRST: 33}, 'p2': {FIRST: 12}}},
        'newActionStudentAppV1': {'v10': 1, 'u': {'p3': {'attempts': [{'group': 'E1', 'first': True, 'month': M, 'score': 9, 'max': 10}, {'group': 'E1', 'first': False, 'month': M, 'score': 10}]}}}}

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- o'quvchi
        s = mk(br, 'student', {**base, '__session': 'p1'})
        s.evaluate(STUB, BOARD)
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"rank\"]');if(b)b.click()}")
        s.wait_for_timeout(1200)
        txt = s.locator('body').inner_text()
        ck('o‘quvchi: reyting sahifasi ochildi', 'Reyting' in txt, txt[:300])
        ck('o‘quvchi: server chaqirildi', s.evaluate('()=>window.__rbCalls') >= 1)
        ck('o‘quvchi: Guruh — faqat T1 (Bekzod 35, Nilufar 30)', 'Bekzod' in txt and 'Nilufar' in txt and 'Aziz E' not in txt, txt[:600])
        ck('o‘quvchi: namunaviy (demo) yozuvi yo‘q', 'namunaviy' not in txt)
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"rk\"][data-k=\"branch\"]');b&&b.click()}")
        s.wait_for_timeout(500)
        txt = s.locator('body').inner_text()
        ck('o‘quvchi: Filial — 26 dagi turk va ingliz birga, 21 yo‘q', 'Aziz E' in txt and 'Uzoq Filial' not in txt, txt[:600])
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"rk\"][data-k=\"center\"]');b&&b.click()}")
        s.wait_for_timeout(500)
        txt = s.locator('body').inner_text()
        tb=txt[txt.find('№'):];ck('o‘quvchi: Markaz — hammasi, 1-o‘rinda 70', 'Uzoq Filial' in tb and tb.find('Uzoq Filial') < tb.find('Aziz E') < tb.find('Bekzod'), tb[:500])
        ck('o‘quvchi: ustoz filtri to‘liq ism bilan (Miss … aralashmaydi)', 'Miss Alfiya ustoz o‘quvchilari' in txt and 'Miss Boshqa ustoz o‘quvchilari' in txt, txt[:500])
        ck('o‘quvchi: o‘z qatori «siz»', 'Bekzod Rahmonov · siz' in txt, txt[:700])
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
        # ---------- «Mening guruhim»: ingliz tili guruhida ball umumiy reytingdan
        s = mk(br, 'student', {**base, '__session': 'p3'})
        s.evaluate(STUB, BOARD)
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"group\"]');if(b)b.click();else{page='group';render()}}")
        s.wait_for_timeout(1200)
        txt = s.locator('body').inner_text()
        ck('mening guruhim (ingliz): ro‘yxatda umumiy reyting bali 41', 'Aziz E' in txt and '41' in txt, txt[:800])
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"gt\"][data-k=\"krank\"]');b&&b.click()}")
        s.wait_for_timeout(600)
        txt = s.locator('body').inner_text()
        ck('mening guruhim (ingliz): Reyting ballari — modul testlari izohi va 41', 'birinchi urinishidan' in txt and '41' in txt, txt[:900])
        ck('mening guruhim: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
        s = mk(br, 'student', {**base, '__session': 'p1'})
        s.evaluate(STUB, BOARD)
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"group\"]');if(b)b.click();else{page='group';render()}}")
        s.wait_for_timeout(1200)
        txt = s.locator('body').inner_text()
        ck('mening guruhim (turk): Bekzod 35, Nilufar 30 (server bilan bir xil)', 'Bekzod' in txt and '35' in txt and '30' in txt, txt[:800])
        s.context.close()
        # ---------- o'qituvchi: server bilan
        for mode in ('server', 'local'):
            t = mk(br, 'teacher', base)
            t.fill('input[name=phone]', '90 706 24 21')
            t.fill('input[name=pin]', '1110')
            t.locator('button:visible:has-text("Kirish")').first.click()
            t.wait_for_timeout(2500)
            if mode == 'server':
                t.evaluate(STUB, BOARD)
            t.locator('button[data-view=more]').click(); t.wait_for_timeout(400)
            t.locator('[data-go=rank]').first.click(); t.wait_for_timeout(1200)
            t.locator('[data-rank="center"]').first.click(); t.wait_for_timeout(500)
            txt = t.locator('#sp-view').inner_text()
            if mode == 'server':
                ck('o‘qituvchi: markaz reytingi serverdan (70 birinchi)', 'Uzoq Filial' in txt and '70' in txt and txt.find('Uzoq Filial') < txt.find('Bekzod'), txt[:600])
            else:
                ck('o‘qituvchi (oflayn): mahalliy hisob — Bekzod 33, Nilufar 12, Aziz 9 (qayta urinish kirmaydi)', 'Bekzod' in txt and '33' in txt and '12' in txt and txt.find('Bekzod') < txt.find('Nilufar') < txt.find('Aziz'), txt[:600])
            t.locator('[data-rank="teacher"]').first.click(); t.wait_for_timeout(400)
            txt = t.locator('#sp-view').inner_text()
            ck(f'o‘qituvchi ({mode}): «Mening o‘quvchilarim» faqat T1', 'Bekzod' in txt and 'Aziz' not in txt, txt[:400])
            ck(f'o‘qituvchi ({mode}): JS xato yo‘q', not t.errs, t.errs)
            t.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
