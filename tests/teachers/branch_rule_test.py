"""Filial qoidasi testi (soxta ma'lumot): bir filial o'qituvchisi boshqa filial ro'yxatlarida ko'rinmaydi.
Ishga tushirish:  python3 tests/teachers/branch_rule_test.py
Tekshiriladi: guruhni tahrirlash/yangi guruh formasi, formada filial almashtirish, guruh ichidagi tahrirlash
ro'yxati (NATeacherOptions), Guruhlar ro'yxatidagi «O'qituvchi» filtri; director, manager, admin."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8793
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def st(i, name, role, br, ph, dirs=None):
    x = {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': '900900', 'status': 'Faol', 'v': 1}
    if dirs:
        x['directions'] = dirs
    return x


def grp(name, teacher, br, direction='Ingliz tili'):
    return {'days': ['tue', 'thu', 'sat'], 'name': name, 'room': '4-xona', 'time': '10:30', 'price': 480000, 'branch': br,
            'course': 'Elementary', 'module': '9-modul', 'status': 'Faol', 'teacher': teacher, 'capacity': 12, 'duration': 90,
            'direction': direction, 'startDate': FIRST, 'endDate': '2027-10-06'}


def seed(sid):
    reg = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 01'),
                    st('A-026', 'Test Admin', 'Administrator', '26-mikrorayon', '+998 90 000 00 02'),
                    st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03'),
                    st('T-1', 'Miss Alfiya', 'O‘qituvchi', '26-mikrorayon', '+998 90 706 24 21', ['Ingliz tili']),
                    st('T-4', 'Indira hoca', 'O‘qituvchi', '26-mikrorayon', '+998 90 706 24 24', ['Turk tili']),
                    st('T-2', 'Miss Jansawle', 'O‘qituvchi', '21-mikrorayon', '+998 90 706 24 22', ['Ingliz tili']),
                    st('T-3', 'Miss Gulxatisha', 'O‘qituvchi', '21-mikrorayon', '+998 90 706 24 23', ['Turk tili'])], 'history': []}
    shared = {'groups': [grp('A 214', 'Miss Alfiya', '26-mikrorayon'), grp('B 072', 'Miss Jansawle', '21-mikrorayon'),
                         grp('BT 256', 'Miss Gulxatisha', '21-mikrorayon', 'Turk tili')],
              'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': shared,
            'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


OPTS = "()=>[...document.querySelector('.group-create-form select[name=teacher]').options].map(o=>o.value).filter(Boolean)"


def run(br, panel, sid):
    print('--- ' + panel)
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    pg.evaluate("()=>showDirectorView('groups')")
    pg.wait_for_timeout(800)
    # tahrirlash: A 214 (26-mikrorayon)
    pg.evaluate("()=>{const b=document.querySelector('[data-group-edit=\"A 214\"]');b&&b.click()}")
    pg.wait_for_timeout(500)
    o = pg.evaluate(OPTS)
    ck(panel + ': tahrirlashda faqat 26-mikrorayon o‘qituvchisi', o == ['Miss Alfiya'], o)
    ck(panel + ': joriy o‘qituvchi tanlangan', pg.evaluate("()=>document.querySelector('.group-create-form select[name=teacher]').value") == 'Miss Alfiya')
    # yo'nalish Turk tili → faqat 26-mikrorayon turk o'qituvchisi + joriy (belgi bilan)
    pg.evaluate("()=>{const f=document.querySelector('.group-create-form');f.elements.direction.value='Turk tili';f.elements.direction.dispatchEvent(new Event('change',{bubbles:true}))}")
    pg.wait_for_timeout(300)
    o = pg.evaluate(OPTS)
    ck(panel + ': Turk yo‘nalishida faqat shu filial turk o‘qituvchisi (+joriy)', 'Indira hoca' in o and 'Miss Gulxatisha' not in o and 'Miss Jansawle' not in o, o)
    pg.evaluate("()=>document.querySelector('.group-create-dialog').close()")
    if panel == 'director':
        # filialni 21 ga almashtirish
        pg.evaluate("()=>{const b=document.querySelector('[data-group-edit=\"A 214\"]');b&&b.click()}")
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{const f=document.querySelector('.group-create-form');f.elements.branch.value='21-mikrorayon';f.elements.branch.dispatchEvent(new Event('change',{bubbles:true}))}")
        pg.wait_for_timeout(300)
        o = pg.evaluate(OPTS)
        txt = pg.evaluate("()=>[...document.querySelector('.group-create-form select[name=teacher]').options].map(o=>o.textContent).join('|')")
        ck('director: filial 21 tanlansa — 21 o‘qituvchisi, 26 dagilar yo‘q', 'Miss Jansawle' in o and 'Indira hoca' not in o, o)
        ck('director: filial almashganda 26 dagi o‘qituvchi tanlovdan tushadi (qaytadan tanlash kerak)', 'Miss Alfiya' not in o and pg.evaluate("()=>document.querySelector('.group-create-form select[name=teacher]').value") == '', txt)
        pg.evaluate("()=>document.querySelector('.group-create-dialog').close()")
    # yangi guruh
    pg.evaluate("()=>document.querySelector('[data-group-create]')?.click()")
    pg.wait_for_timeout(400)
    o = pg.evaluate(OPTS)
    ck(panel + ': yangi guruhda boshqa filial o‘qituvchisi yo‘q', 'Miss Jansawle' not in o and 'Miss Gulxatisha' not in o and 'Miss Alfiya' in o, o)
    pg.evaluate("()=>document.querySelector('.group-create-dialog').close()")
    # guruh ichidagi tahrirlash ro'yxati
    o = pg.evaluate("()=>NATeacherOptions('Miss Alfiya','26-mikrorayon')")
    ck(panel + ': NATeacherOptions faqat filial', sorted(o) == ['Indira hoca', 'Miss Alfiya'], o)
    if panel == 'director':
        o = pg.evaluate("()=>NATeacherOptions('Miss Jansawle','21-mikrorayon')")
        ck('director: 21 uchun ro‘yxat', sorted(o) == ['Miss Gulxatisha', 'Miss Jansawle'], o)
    # Guruhlar filtri
    o = pg.evaluate("()=>[...document.querySelector('#groups-teacher').options].map(o=>o.value).filter(Boolean)")
    if panel == 'director':
        ck('director: barcha filiallarda filtr hammasini ko‘rsatadi', set(o) >= {'Miss Alfiya', 'Miss Jansawle'}, o)
    else:
        ck(panel + ': Guruhlar filtrida boshqa filial o‘qituvchisi yo‘q', 'Miss Jansawle' not in o and 'Miss Gulxatisha' not in o, o)
    ck(panel + ': JS xato yo‘q', not errs, errs)
    ctx.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        run(br, 'director', 'D-001')
        run(br, 'manager', 'FM-026')
        run(br, 'admin', 'A-026')
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
