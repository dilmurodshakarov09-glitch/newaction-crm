"""Rus/Turk tili: davomatdan oldin dars modulini tanlash majburiy (ingliz tilidagidek). Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/rt_topic_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8795
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def grp(name, direction, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000, 'branch': '26-mikrorayon',
         'course': 'X', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction,
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def seed(g):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Turk tili', 'Rus tili', 'Kids', 'Ingliz tili']}], 'history': []}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33'}],
          'enrollments': [{'id': 'e1', 'group': g['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}}],
          'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def open_att(br, g):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(g)))
    pg.goto(f'http://127.0.0.1:{PORT}/teacher.html')
    pg.wait_for_timeout(2500)
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '1110')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(500)
    pg.locator(f'[data-group="{g["name"]}"]').first.click()
    pg.wait_for_timeout(600)
    pg.locator('[data-gtab="Davomat"]').first.click()
    pg.wait_for_timeout(600)
    return pg


SH = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for direction, book, val, topic in [('Turk tili', 'Turk tili', '1-3', '1C'), ('Rus tili', 'Rus tili', '2-5', '2.1')]:
            tag = direction
            pg = open_att(br, grp('G-' + book[:3], direction, {'book': book, 'klevel': int(val[0]), 'kmod': 2}))
            ck(tag + ': modul tanlovi chiqdi', pg.locator('#kr-sel').count() == 1)
            ck(tag + ': tanlovsiz davomat tugmalari yo‘q', pg.locator('[data-mark]').count() == 0)
            opts = pg.evaluate("()=>[...document.querySelectorAll('#kr-sel option')].map(o=>o.textContent)")
            ck(tag + ': CRM dagi kodlar ko‘rinadi', any(topic in o for o in opts), opts[:8])
            pg.select_option('#kr-sel', val)
            pg.wait_for_timeout(700)
            ck(tag + ': tanlagach davomat ochildi', pg.locator('[data-mark]').count() == 3)
            ck(tag + ': sana tugmasida mavzu', topic in pg.locator('.tc-dates').inner_text(), pg.locator('.tc-dates').inner_text()[:200])
            d = pg.evaluate(SH)
            ev = [e for e in d['events'] if e.get('type') == 'group-module']
            ck(tag + ': hodisa saqlandi', ev and ev[-1].get('topic') == topic, ev)
            g2 = d['groups'][0]
            ck(tag + ': joriy daraja/modul yangilandi', str(g2.get('klevel')) == val.split('-')[0] and str(g2.get('kmod')) == val.split('-')[1], g2)
            pg.locator('[data-mark][data-v="present"]').first.click()
            pg.wait_for_timeout(500)
            d = pg.evaluate(SH)
            ck(tag + ': davomat qo‘yildi', 'present' in (d['enrollments'][0].get('marks') or {}).values(), d['enrollments'][0])
            ck(tag + ': JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
        # Kids (2026-12-21): ham modul tanlash majburiy (batafsil: tests/teachers/kids_module_test.py)
        pg = open_att(br, grp('G-Kid', 'Kids', {'book': 'Go Getter', 'klevel': 1, 'kmod': 1}))
        ck('Kids: modul tanlovi so‘raladi', pg.locator('#kr-sel').count() == 1 and pg.locator('[data-mark]').count() == 0)
        ck('Kids: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
        # Ingliz tili o'zgarmagan
        pg = open_att(br, grp('G-Eng', 'Ingliz tili', {'course': 'Elementary', 'module': '3-modul'}))
        ck('Ingliz: eski tanlov (lm-sel) ishlaydi', pg.locator('#lm-sel').count() == 1 and pg.locator('[data-mark]').count() == 0)
        ck('Ingliz: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
