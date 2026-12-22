"""Kids (Go Getter / Family and Friends): darslik va daraja tanlangach, har dars sanasi uchun modul tanlash majburiy (Go Getter 0–8),
tanlovsiz davomat yo‘q, tanlagach davomat ochiladi, mavzu sana tugmasida ko‘rinadi. Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/kids_module_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8789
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
        # Go Getter 1: modullar 0–8, faqat joriy daraja
        pg = open_att(br, grp('G-GG1', 'Kids', {'book': 'Go Getter', 'klevel': 1, 'kmod': 7}))
        ck('GG1: modul tanlovi chiqdi', pg.locator('#kr-sel').count() == 1)
        ck('GG1: tanlovsiz davomat tugmalari yo‘q', pg.locator('[data-mark]').count() == 0)
        vals = pg.evaluate("()=>[...document.querySelectorAll('#kr-sel option')].filter(o=>o.value).map(o=>o.value)")
        txt = pg.evaluate("()=>[...document.querySelectorAll('#kr-sel option')].filter(o=>o.value).map(o=>o.textContent)")
        ck('GG1: 9 ta modul 0–8, faqat Go Getter 1', vals == [f'1-{i}' for i in range(9)], vals)
        ck('GG1: yozuv «0-modul» (darajasiz)', txt and txt[0].startswith('0-modul') and '· joriy' in txt[7], txt)
        pg.select_option('#kr-sel', '1-0')
        pg.wait_for_timeout(700)
        ck('GG1: 0-modul tanlangach davomat ochildi', pg.locator('[data-mark]').count() == 3)
        ck('GG1: sana tugmasida mavzu', '0-modul' in pg.locator('.tc-dates').inner_text() and 'Go Getter' not in pg.locator('.tc-dates').inner_text())
        d = pg.evaluate(SH)
        ev = [e for e in d['events'] if e.get('type') == 'group-module']
        ck('GG1: hodisa saqlandi', ev and ev[-1].get('topic') == '0-modul', ev)
        ck('GG1: joriy modul 0 bo‘ldi', str(d['groups'][0].get('kmod')) == '0' and str(d['groups'][0].get('klevel')) == '1', d['groups'][0])
        pg.locator('[data-mark][data-v="present"]').first.click()
        pg.wait_for_timeout(500)
        d = pg.evaluate(SH)
        ck('GG1: davomat qo‘yildi', 'present' in (d['enrollments'][0].get('marks') or {}).values(), d['enrollments'][0])
        ck('GG1: sarlavhada daraja va mavzu alohida', 'Daraja: Go Getter 1 · Mavzu: 0-modul' in pg.inner_text('body'))
        ck('GG1: JS xato yo‘q', not pg.errs, pg.errs)
        # Darslik bo'limi: daraja tanlovi
        pg.locator('[data-gtab="Darslik"]').first.click(); pg.wait_for_timeout(500)
        lab = pg.evaluate("()=>{const s=document.querySelector('#k-lv');return s?[s.closest('label').firstChild.textContent.trim(),[...s.options].map(o=>o.textContent)]:null}")
        ck('Darslik: «Daraja» va Go Getter 1–4', lab and lab[0] == 'Daraja' and lab[1] == ['Go Getter 1', 'Go Getter 2', 'Go Getter 3', 'Go Getter 4'], lab)
        mods = pg.evaluate("()=>[...document.querySelectorAll('#k-mod option')].map(o=>o.value)")
        ck('Darslik: joriy modul 0–8', mods == [str(i) for i in range(9)], mods)
        pg.context.close()
        # Go Getter 3: faqat 3-daraja modullari
        pg = open_att(br, grp('G-GG3', 'Kids', {'book': 'Go Getter', 'klevel': 3, 'kmod': 2}))
        vals = pg.evaluate("()=>[...document.querySelectorAll('#kr-sel option')].filter(o=>o.value).map(o=>o.value)")
        ck('GG3: faqat Go Getter 3 · 0–8', vals == [f'3-{i}' for i in range(9)], vals)
        pg.select_option('#kr-sel', '3-8'); pg.wait_for_timeout(600)
        ck('GG3: 8-modul tanlandi, davomat ochildi', pg.locator('[data-mark]').count() == 3 and '8-modul' in pg.locator('.tc-dates').inner_text())
        ck('GG3: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
        # Family and Friends 2: 1–15
        pg = open_att(br, grp('G-FF', 'Kids', {'book': 'Family and Friends', 'klevel': 2, 'kmod': 4}))
        vals = pg.evaluate("()=>[...document.querySelectorAll('#kr-sel option')].filter(o=>o.value).map(o=>o.value)")
        ck('F&F 2: modullar 1–15', vals == [f'2-{i}' for i in range(1, 16)], vals)
        ck('F&F: tanlovsiz davomat yo‘q', pg.locator('[data-mark]').count() == 0)
        ck('F&F: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
        # Kids: «Baholash» bo'limi yo'q, o'quvchi sahifasida modul baholari o'rniga reyting ballari
        pg = open_att(br, grp('G-NOGR', 'Kids', {'book': 'Go Getter', 'klevel': 1, 'kmod': 2}))
        tabs = pg.evaluate("()=>[...document.querySelectorAll('[data-gtab]')].map(b=>b.dataset.gtab)")
        ck('Kids: «Baholash» bo‘limi yo‘q', 'Baholash' not in tabs and 'Reyting ballari' in tabs, tabs)
        pg.evaluate("()=>{const k=JSON.parse(localStorage.getItem('newActionKidsV1')||'{}');k.daily=k.daily||{};k.daily.p1={['%s']:30};localStorage.setItem('newActionKidsV1',JSON.stringify(k))}" % (time.strftime('%Y-%m-') + '01'))
        pg.locator('[data-gtab="O‘quvchilar"]').first.click(); pg.wait_for_timeout(500)
        pg.locator('[data-stu="p1"]').first.click(); pg.wait_for_timeout(600)
        body = pg.locator('#sp-view').inner_text()
        ck('Kids o‘quvchi sahifasi: reyting ballari, modul bahosi yo‘q', pg.locator('[data-kstu-pts]').count() == 1 and '30/35' in body and 'SKILLLAR' not in body.upper().replace('SKILLLAR (', 'X'), body[:400])
        ck('Kids o‘quvchi: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
        # Darslik tanlanmagan Kids guruhi: avval darslik
        pg = open_att(br, grp('G-NB', 'Kids', {}))
        ck('Darsliksiz: avval darslik so‘raladi', pg.locator('[data-gtab="Darslik"]').count() >= 1 and pg.locator('#kr-sel').count() == 0 and pg.locator('[data-mark]').count() == 0)
        ck('Darsliksiz: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
