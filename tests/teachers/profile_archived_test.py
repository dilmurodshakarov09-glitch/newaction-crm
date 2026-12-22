"""O'qituvchi profilidagi «Guruhlar»: yopilgan (Arxiv/Yakunlangan) guruhlar ko'rinmaydi (Dilmurod, 2026-12-22). Soxta ma'lumot.
Ishga tushirish: python3 tests/teachers/profile_archived_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8807
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br, pin):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1}


def grp(name, teacher, tid=None):
    g = {'days': ['tue', 'thu', 'sat'], 'name': name, 'room': '4-xona', 'time': '10:30', 'price': 480000, 'branch': '26-mikrorayon',
         'course': 'Elementary', 'module': '9-modul', 'status': 'Faol', 'teacher': teacher, 'capacity': 12, 'duration': 90,
         'direction': 'Ingliz tili', 'startDate': FIRST, 'endDate': '2027-10-06'}
    if tid:
        g['teacherId'] = tid
    return g


def seed(sid, groups, extra_staff=()):
    reg = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon', '9007'),
                    staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'),
                    staff('T-1', 'Miss Alfiya', 'O‘qituvchi', '+998 90 706 24 21', '26-mikrorayon', '901010'),
                    *extra_staff], 'history': []}
    shared = {'groups': groups,
              'people': [{'id': 'p1', 'name': 'Test Oquvchi', 'phone': '+998 90 111 22 33', 'pin': '1234', 'directions': ['Ingliz tili']}],
              'enrollments': [{'id': 'e1', 'group': 'A 214', 'joined': FIRST, 'status': 'Faol', 'balance': 0, 'personId': 'p1', 'marks': {}}],
              'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': shared,
            'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def open_page(br, panel, s):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(s))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return pg


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-1')]:
            old, end, plan = grp('Eski', 'Miss Alfiya', 'T-1'), grp('Tugagan', 'Miss Alfiya', 'T-1'), grp('Yangi', 'Miss Alfiya', 'T-1')
            old['status'] = 'Arxiv'; end['status'] = 'Yakunlangan'; plan['status'] = 'Rejalashtirilgan'
            pg = open_page(br, panel, seed(sid, [old, grp('A 214', 'Miss Alfiya', 'T-1'), end, plan], [staff('A-1', 'Test Admin', 'Administrator', '+998 90 000 00 05', '26-mikrorayon', '9008')]))
            pg.evaluate("()=>NewActionTeacherProfile.open({id:'T-1',name:'Miss Alfiya',phone:'+998 90 706 24 21',branch:'26-mikrorayon'})"); pg.wait_for_timeout(400)
            n = pg.evaluate("()=>[...document.querySelectorAll('[data-teacher-group]')].map(b=>b.dataset.teacherGroup)")
            ck(panel + ': faqat ochiq guruhlar', n == ['A 214', 'Yangi'], n)
            ck(panel + ': soni (2), birinchi tanlangani ochiq guruh', '(2)' in pg.evaluate("()=>document.querySelector('.teacher-profile-groups h3').textContent") and 'A 214' in pg.evaluate("()=>document.querySelector('[data-selected-group]').textContent"))
            ck(panel + ': arxiv guruh o‘chmagan', len(pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups")) == 4)
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
