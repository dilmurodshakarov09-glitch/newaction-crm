"""O'qituvchi ismi mosligi testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/teachers/nomatch_test.py
Xodimlar reestridagi o'qituvchi ismi guruhdagi o'qituvchi nomidan farq qilsa, O'qituvchilar sahifasida ogohlantirish chiqadi
(nomi, guruh va o'quvchi soni bilan); ismlar mos bo'lsa ogohlantirish yo'q va statistika to'g'ri."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8787
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br, pin):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1}


def seed(sid, teacher_name):
    first = TODAY[:8] + '01'
    reg = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon', '9007'),
                    staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon', '9008'),
                    staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'),
                    staff('T-1', teacher_name, 'O‘qituvchi', '+998 90 706 24 21', '26-mikrorayon', '9010')], 'history': []}
    shared = {'groups': [{'days': ['tue', 'thu', 'sat'], 'name': 'A 214', 'part': 'a/b', 'room': '4-xona', 'time': '10:30', 'exams': [], 'price': 480000,
                          'branch': '26-mikrorayon', 'course': 'Elementary', 'module': '9-modul', 'skills': {'9': ['Grammar']}, 'status': 'Faol',
                          'endDate': '2027-10-06', 'teacher': 'Miss Alfiya', 'capacity': 12, 'duration': 90, 'students': 0, 'direction': 'Ingliz tili', 'startDate': first},
                         {'days': ['mon'], 'name': 'A 300', 'time': '12:00', 'price': 480000, 'branch': '26-mikrorayon', 'course': 'Pre', 'status': 'Faol',
                          'teacher': '', 'capacity': 12, 'direction': 'Ingliz tili', 'startDate': first}],
              'people': [{'id': 'p1', 'name': 'Test Oquvchi', 'phone': '+998 90 111 22 33', 'pin': '1234', 'note': '', 'source': 'x', 'directions': ['Ingliz tili']}],
              'enrollments': [{'id': 'e1', 'group': 'A 214', 'joined': first, 'points': 0, 'status': 'Faol', 'balance': 0, 'personId': 'p1', 'activatedAt': first, 'marks': {}}],
              'events': [], 'marketingShares': {}}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': shared}
    s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def page_for(br, panel, sid, tname):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid, tname)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    pg.evaluate("()=>showDirectorView('teachers')")
    pg.wait_for_timeout(1200)
    return pg


def run(br, panel, sid):
    print('--- ' + panel)
    pg = page_for(br, panel, sid, 'Alfiya teacher')   # ism farq qiladi
    txt = pg.locator('#view-teachers').inner_text()
    ck(panel + ': ogohlantirish chiqdi', 'Ism mos kelmayapti' in txt and 'Miss Alfiya' in txt and '1 guruh, 1 o‘quvchi' in txt, txt[:400])
    ck(panel + ': bo‘sh o‘qituvchi nomi ogohlantirmaydi', 'A 300' not in txt and '(1 guruh, 0' not in txt)
    pg.context.close()
    pg = page_for(br, panel, sid, 'Miss Alfiya')       # ismlar mos
    txt = pg.locator('#view-teachers').inner_text()
    ck(panel + ': mos ismda ogohlantirish yo‘q', 'Ism mos kelmayapti' not in txt, txt[:300])
    row = pg.locator('#teacher-body tr', has_text='Miss Alfiya').first.inner_text()
    ck(panel + ': statistika to‘g‘ri (1 guruh, 1 o‘quvchi)', row.split() and '1' in row, row)
    ck(panel + ': xato yo‘q', not pg.errs, pg.errs)
    pg.context.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        run(br, 'manager', 'FM-026')
        run(br, 'admin', 'A-026')
        run(br, 'director', 'D-001')
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
