"""Guruh ↔ o'qituvchi ID bo'yicha bog'lanishi testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/teachers/teacher_id_test.py
1) eski guruhlarga teacherId avtomatik yoziladi; 2) reestrda ism o'zgarsa guruhdagi ism ID bo'yicha yangilanadi,
statistika 0 ga tushmaydi, ogohlantirish chiqmaydi; 3) guruhga boshqa o'qituvchi tanlansa teacherId ham almashadi;
4) teacher.html o'z guruhini ID bo'yicha topadi (guruhdagi ism eskirgan bo'lsa ham)."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8792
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


GJS = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups"


def run(br, panel, sid):
    print('--- ' + panel)
    pg = open_page(br, panel, seed(sid, [grp('A 214', 'Miss Alfiya')]))
    pg.evaluate("()=>NA_TLINK.sync()")
    g = pg.evaluate(GJS)[0]
    ck(panel + ': eski guruhga teacherId yozildi', g.get('teacherId') == 'T-1', g)
    # reestrda ism o'zgaradi (UI'siz, masalan eski qurilma ustiga yozgandek)
    pg.evaluate("""()=>{const r=JSON.parse(localStorage.getItem('newActionStaffRegistryV1'));r.list.find(x=>x.id==='T-1').name='Alfiya Karimova';
      localStorage.setItem('newActionStaffRegistryV1',JSON.stringify(r));document.dispatchEvent(new CustomEvent('newaction:staff-changed'))}""")
    pg.wait_for_timeout(600)
    g = pg.evaluate(GJS)[0]
    ck(panel + ': ism o‘zgarganda guruhdagi ism ham yangilandi', g.get('teacher') == 'Alfiya Karimova' and g.get('teacherId') == 'T-1', g)
    pg.evaluate("()=>showDirectorView('teachers')")
    pg.wait_for_timeout(1000)
    txt = pg.locator('#view-teachers').inner_text()
    row = pg.locator('#teacher-body tr', has_text='Alfiya Karimova').first.inner_text()
    ck(panel + ': O‘qituvchilar sahifasida 1 guruh / 1 o‘quvchi', [c.strip() for c in row.split('\t')][4:6] == ['1', '1'], row)
    ck(panel + ': ogohlantirish yo‘q', 'Ism mos kelmayapti' not in txt)
    # guruhga boshqa o'qituvchi tanlanadi
    pg.evaluate("""()=>{const r=JSON.parse(localStorage.getItem('newActionStaffRegistryV1'));r.list.push({id:'T-2',name:'Miss Bibi',role:'O‘qituvchi',position:'O‘qituvchi',phone:'+998 90 706 24 22',branch:'26-mikrorayon',status:'Faol',v:1});
      localStorage.setItem('newActionStaffRegistryV1',JSON.stringify(r));const g=DirectorStore.data.groups.find(x=>x.name==='A 214');DirectorStore.putGroup({...g,teacher:'Miss Bibi'},'A 214')}""")
    pg.wait_for_timeout(300)
    pg.evaluate("()=>NA_TLINK.sync()")
    g = pg.evaluate(GJS)[0]
    ck(panel + ': boshqa o‘qituvchi tanlanganda teacherId almashdi', g.get('teacher') == 'Miss Bibi' and g.get('teacherId') == 'T-2', g)
    ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs)
    pg.context.close()


def teacher_panel(br):
    print('--- teacher')
    s = seed('T-1', [grp('A 214', 'Eski ism', 'T-1'), grp('A 300', 'Miss Alfiya', 'T-9')])
    pg = open_page(br, 'teacher', s)
    if pg.locator('input[name=phone]').count() and pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '901010')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(3000)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(800)
    btns, body = [], ''
    for tab in ['Toq kunlar', 'Juft kunlar']:
        pg.locator(f'button:visible:has-text("{tab}")').first.click()
        pg.wait_for_timeout(500)
        btns += pg.evaluate("()=>[...document.querySelectorAll('[data-group]')].map(b=>b.dataset.group)")
        body += pg.evaluate("()=>document.body.innerText")
    ck('teacher: guruh ID bo‘yicha topildi (ism eskirgan)', 'A 214' in btns or 'A 214' in body, btns)
    ck('teacher: boshqa ID dagi guruh ko‘rinmaydi (ism mos bo‘lsa ham)', 'A 300' not in btns and 'A 300' not in body, btns)
    ck('teacher: JS xato yo‘q', not pg.errs, pg.errs)
    pg.context.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        run(br, 'manager', 'FM-026')
        run(br, 'director', 'D-001')
        run(br, 'admin', 'FM-026')
        teacher_panel(br)
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
