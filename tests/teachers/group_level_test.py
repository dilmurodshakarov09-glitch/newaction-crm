"""Guruh darajasi (Dilmurod, 2026-12-22): Kids/Rus/Turk ustozi avval darajani belgilaydi, modul ro'yxatida faqat shu daraja modullari.
Ishga tushirish: python3 tests/teachers/group_level_test.py"""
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
OPT = "()=>[...document.querySelectorAll('#kr-sel option')].filter(o=>o.value).map(o=>o.value)"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for d0, course, lv, n, lab, course2 in [('Turk tili', 'Tu`rk tili', 'Turk tili|2', 18, 'A2', 'Turk tili A2'), ('Rus tili', 'Rus tili', 'Rus tili|1', 22, 'A1', 'Rus tili A1'),
                                       ('Kids', 'Kids Rus tili', 'Rus tili|1', 22, 'A1', 'Kids Rus tili'),
                                       ('Rus tili', 'Individual Rus', 'Rus tili|4', 6, 'B2', 'Individual Rus'), ('Kids', 'Kids English', 'Go Getter|3', 9, 'Go Getter 3', 'Kids English'),
                                       ('Kids', 'Family and Friends 1', 'Family and Friends|2', 15, 'Family and Friends 2', 'Family and Friends 2')]:
            tag = f'{d0} «{course}»'
            pg = open_att(br, grp('G-lv', d0, {'course': course, 'price': 480000}))
            cnt = pg.locator('[data-krlv]').count()
            ck(tag + ': avval daraja so‘raladi', cnt == (10 if d0 == 'Kids' and 'Rus' not in course else 4) and pg.locator('#kr-sel').count() == 0 and pg.locator('[data-mark]').count() == 0, cnt)
            pg.locator(f'[data-krlv="{lv}"]').click(); pg.wait_for_timeout(500)
            v = pg.evaluate(OPT); l = lv.split('|')[1]
            ck(tag + f': faqat {lab} modullari ({n} ta)', len(v) == n and all(x.startswith(l + '-') for x in v), v)
            ck(tag + ': davomat hali yopiq', pg.locator('[data-mark]').count() == 0)
            d = pg.evaluate(SH); g = d['groups'][0]
            ck(tag + ': saqlandi, kurs nomi to‘g‘ri, narx o‘zgarmadi', str(g.get('klevel')) == l and g.get('course') == course2 and g.get('price') == 480000, g)
            ck(tag + ': dars mavzusi o‘zi yozilmaydi', not [e for e in d['events'] if e['type'] == 'group-module'] and any(e['type'] == 'group-level' for e in d['events']), d['events'])
            pg.select_option('#kr-sel', v[1]); pg.wait_for_timeout(500)
            ck(tag + ': modul tanlangach davomat ochildi', pg.locator('[data-mark]').count() == 3)
            tops = [e['topic'] for e in pg.evaluate(SH)['events'] if e['type'] == 'group-module']
            ck(tag + ': mavzuda daraja yo‘q, daraja alohida', len(tops) == 1 and '·' not in tops[0] and f'Daraja: {lab} · Mavzu: {tops[0]}' in pg.inner_text('body'), tops)
            old = pg.evaluate("()=>{const k='newActionDirectorSharedV1',d=JSON.parse(localStorage.getItem(k)),e=d.events.find(x=>x.type==='group-module');e.topic='A1 · 6A modul';localStorage.setItem(k,JSON.stringify(d));return 1}")
            pg.locator('[data-gtab="Davomat"]').first.click(); pg.wait_for_timeout(500)
            ck(tag + ': eski «A1 · 6A modul» → «6A»', '6A' in pg.locator('.tc-dates').inner_text() and 'A1 ·' not in pg.locator('.tc-dates').inner_text() and 'modul' not in pg.locator('.tc-dates').inner_text(), pg.locator('.tc-dates').inner_text()[:200])
            ck(tag + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        # darajani o'zgartirish + oxirgi modul eslatmasi
        pg = open_att(br, grp('G-ch', 'Turk tili', {'book': 'Turk tili', 'klevel': 1, 'kmod': 18, 'course': 'Turk tili A1'}))
        ck('Oxirgi modul: keyingi daraja eslatmasi', 'A2' in pg.locator('[data-krlast]').inner_text())
        pg.locator('[data-krlved]').click(); pg.wait_for_timeout(300)
        ck('O‘zgartirish: joriy daraja belgilangan', pg.locator('.kr-lvs button.on').inner_text() == 'A1')
        pg.locator('[data-krlvx]').click(); pg.wait_for_timeout(300)
        ck('Bekor qilish: A1 qoldi', all(x.startswith('1-') for x in pg.evaluate(OPT)) and pg.locator('#kr-sel').count() == 1)
        pg.locator('[data-krlved]').click(); pg.wait_for_timeout(300)
        pg.screenshot(path='/tmp/kr_level.png')
        pg.locator('[data-krlv="Turk tili|2"]').click(); pg.wait_for_timeout(500)
        v = pg.evaluate(OPT); g = pg.evaluate(SH)['groups'][0]
        ck('A2 ga o‘tdi: faqat A2, boshidan', len(v) == 18 and all(x.startswith('2-') for x in v) and g['course'] == 'Turk tili A2' and g['kmod'] == 1, g)
        pg.screenshot(path='/tmp/kr_module.png')
        # Darslik bo'limi orqali daraja: bugungi dars mavzusi o'zi yozilib qolmaydi
        pg.locator('[data-gtab="Darslik"]').first.click(); pg.wait_for_timeout(400)
        pg.select_option('#k-lv', '3'); pg.wait_for_timeout(300); pg.locator('[data-kplan]').click(); pg.wait_for_timeout(500)
        d = pg.evaluate(SH)
        ck('Darslik: B1 saqlandi, mavzu yozilmadi', str(d['groups'][0]['klevel']) == '3' and not [e for e in d['events'] if e['type'] == 'group-module'], d['groups'][0])
        pg.locator('[data-gtab="Davomat"]').first.click(); pg.wait_for_timeout(500)
        ck('Darslikdan keyin: faqat B1 modullari', all(x.startswith('3-') for x in pg.evaluate(OPT)) and len(pg.evaluate(OPT)) == 18)
        ck('O‘zgartirish: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
