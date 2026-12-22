"""Intermediate'dan keyingi 3 kurs: Upper-Intermediate, Multilevel, IELTS (Dilmurod, 2026-12-21). Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/adv_course_test.py
O'qituvchi: Intermediate tugamaguncha 3 kurs qulf; 12 b darsi tanlangach davomatda «qaysi kursni o'tasiz?» so'raladi, tanlangach
guruh kursi o'zgaradi. Shu 3 kursda dars mavzusi qo'lda yoziladi (ro'yxatdan tanlanmaydi), mavzusiz davomat yo'q.
O'quvchi: shu 3 kursda «Modullar» bo'limi va materiallar yo'q."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8793
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
SH = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))"


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def grp(name, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000, 'branch': '26-mikrorayon',
         'course': 'Intermediate', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': 'Ingliz tili',
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def seed(g, events=None):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}], 'history': []}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33', 'pin': '1234'}],
          'enrollments': [{'id': 'e1', 'group': g['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}}],
          'events': events or [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){if(seed.__session)sessionStorage.setItem('naStudentSession',seed.__session);"
            "for(const k in seed)if(k!=='__session')localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));"
            "sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def page(br, s, panel):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(s))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return pg


def teacher(br, g, tab='Davomat', events=None):
    pg = page(br, seed(g, events), 'teacher')
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '1110')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(500)
    pg.locator(f'[data-group="{g["name"]}"]').first.click()
    pg.wait_for_timeout(600)
    tabs(pg, tab)
    return pg


def tabs(pg, tab):
    pg.locator(f'[data-gtab="{tab}"]').first.click()
    pg.wait_for_timeout(600)


def view(pg):
    return pg.locator('body').inner_text()


def click(pg, sel, wait=500):
    """Element bo'lsa bosadi (bo'lmasa test FAIL bilan davom etadi, osilib qolmaydi)."""
    if pg.locator(sel).count():
        pg.locator(sel).first.click()
        pg.wait_for_timeout(wait)
        return True
    return False


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- Intermediate tugamagan: 3 kurs qulf
        pg = teacher(br, grp('G-Int', {'module': '7-modul', 'part': 'a'}), 'Modul')
        txt = view(pg)
        ck('Intermediate (7 a): Modul bo‘limida 3 kurs qulf bilan', all(x in txt for x in ['Upper-Intermediate', 'Multilevel', 'IELTS']) and '🔒' in txt, txt[:900])
        ck('Intermediate (7 a): kurs tanlash tugmalari yo‘q', pg.locator('[data-advc]').count() == 0)
        tabs(pg, 'Davomat')
        ck('Intermediate (7 a): davomatda kurs so‘ralmaydi, modul tanlovi bor', pg.locator('[data-advc]').count() == 0 and pg.locator('#lm-sel').count() == 1)
        ck('Intermediate (7 a): JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- Intermediate tugadi (12 b): o'qituvchidan so'raladi
        pg = teacher(br, grp('G-Fin', {'module': '12-modul', 'part': 'b'}))
        txt = view(pg)
        ck('Intermediate tugadi: davomatda «qaysi kursni o‘tasiz» so‘raladi', pg.locator('[data-advc]').count() == 3 and 'Intermediate' in txt, txt[:900])
        names = pg.evaluate("()=>[...document.querySelectorAll('[data-advc]')].map(b=>b.dataset.advc)")
        ck('Intermediate tugadi: 3 ta tanlov', sorted(names) == ['IELTS', 'Multilevel', 'Upper-Intermediate'], names)
        click(pg, '[data-advc="IELTS"]', 400)
        ck('tanlash: tasdiqlash oynasi chiqdi', pg.locator('dialog [data-advok]').count() == 1)
        click(pg, 'dialog [data-x]', 300)
        ck('tanlash: bekor qilinsa kurs o‘zgarmaydi', pg.evaluate(SH)['groups'][0]['course'] == 'Intermediate')
        click(pg, '[data-advc="IELTS"]', 400)
        click(pg, 'dialog [data-advok]', 700)
        d = pg.evaluate(SH)
        g = d['groups'][0]
        ck('tanlash: guruh kursi IELTS bo‘ldi, modul tozalandi', g['course'] == 'IELTS' and not g.get('module') and not g.get('part'), g)
        ev = [e for e in d['events'] if e.get('type') == 'group-course']
        ck('tanlash: tarixga yozildi', ev and 'IELTS' in ev[-1].get('text', '') and 'Intermediate' in ev[-1].get('text', ''), ev)
        ck('tanlash: endi mavzu qo‘lda yoziladi (ro‘yxat yo‘q)', pg.locator('#adv-topic').count() == 1 and pg.locator('#lm-sel').count() == 0 and pg.locator('[data-advc]').count() == 0)
        ck('Intermediate tugadi: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- 3 kursdan biri: mavzu qo'lda, mavzusiz davomat yo'q
        for course in ['Multilevel', 'Upper-intermediate', 'IELTS']:
            pg = teacher(br, grp('G-' + course[:4], {'course': course, 'module': '3-modul', 'part': 'a/b'}))
            ck(course + ': mavzu maydoni bor, modul ro‘yxati yo‘q', pg.locator('#adv-topic').count() == 1 and pg.locator('#lm-sel').count() == 0)
            ck(course + ': mavzusiz davomat tugmalari yo‘q', pg.locator('[data-mark]').count() == 0)
            if pg.locator('#adv-topic').count():
                pg.locator('#adv-topic').fill('   ')
            click(pg, '[data-advsave]')
            ck(course + ': bo‘sh mavzu qabul qilinmaydi', pg.locator('[data-mark]').count() == 0 and not [e for e in pg.evaluate(SH)['events'] if e.get('type') == 'group-module'])
            topic = 'Unit 4 · Writing Task 1'
            if pg.locator('#adv-topic').count():
                pg.locator('#adv-topic').fill(topic)
            click(pg, '[data-advsave]', 700)
            d = pg.evaluate(SH)
            ev = [e for e in d['events'] if e.get('type') == 'group-module']
            ck(course + ': mavzu hodisasi saqlandi', ev and ev[-1].get('topic') == topic, ev)
            ck(course + ': guruhning joriy moduli = yozilgan mavzu', d['groups'][0].get('module') == topic and not d['groups'][0].get('part'), d['groups'][0])
            ck(course + ': mavzudan keyin davomat ochildi', pg.locator('[data-mark]').count() == 3)
            ck(course + ': sana tugmasida mavzu', 'Unit 4' in pg.locator('.tc-dates').inner_text())
            click(pg, '[data-mark][data-v="present"]')
            ck(course + ': davomat qo‘yildi', 'present' in (pg.evaluate(SH)['enrollments'][0].get('marks') or {}).values())
            tabs(pg, 'Modul')
            txt = view(pg)
            ck(course + ': Modul bo‘limida ro‘yxat yo‘q, joriy mavzu ko‘rinadi', pg.locator('#mod-sel').count() == 0 and topic in txt, txt[:600])
            for t in ['Jurnal', 'Reyting ballari', 'Imtihonlar', 'O‘quvchilar', 'Wordlist', 'Tarix']:
                if pg.locator(f'[data-gtab="{t}"]').count():
                    tabs(pg, t)
            ck(course + ': JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()

        # ---------- Multilevel Turbo va boshqa kurslar o'zgarmagan
        pg = teacher(br, grp('G-Turb', {'course': 'Multilevel Turbo', 'module': '3-modul', 'part': 'a/b'}))
        ck('Multilevel Turbo: mavzu qo‘lda emas, daraja + modul ro‘yxatdan (turbo_test)', pg.locator('#lm-sel').count() == 1 and pg.locator('#lm-lv').count() == 1 and pg.locator('#adv-topic').count() == 0)
        pg.context.close()
        pg = teacher(br, grp('G-Ele', {'course': 'Elementary', 'module': '12-modul', 'part': 'c/d'}))
        ck('Elementary 12 c/d: kurs so‘ralmaydi', pg.locator('[data-advc]').count() == 0 and pg.locator('#lm-sel').count() == 1)
        pg.context.close()

        # ---------- o'quvchi: 3 kursda Modullar va materiallar yo'q
        g = grp('G-IE', {'course': 'IELTS', 'module': 'Unit 4 · Writing Task 1'})
        ev = [{'id': 'x1', 'type': 'group-module', 'group': 'G-IE', 'lessonDate': FIRST, 'date': FIRST, 'at': FIRST + 'T10:00:00Z', 'topic': 'Unit 4 · Writing Task 1', 'text': 'mavzu'}]
        s = page(br, {**seed(g, ev), '__session': 'p1'}, 'student')
        s.evaluate("()=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"home\"]');if(b)b.click()}")
        s.wait_for_timeout(600)
        ck('o‘quvchi (IELTS): «Modullar» bo‘limi yo‘q', s.locator('[data-act="nav"][data-p="modules"]').count() == 0,
           s.evaluate("()=>[...document.querySelectorAll('[data-act=\"nav\"]')].map(b=>b.dataset.p)"))
        txt = s.locator('#v').inner_text()
        ck('o‘quvchi (IELTS): bosh sahifada kurs va mavzu, materiallar yo‘qligi', 'IELTS' in txt and 'Unit 4' in txt and 'material' in txt.lower(), txt[:700])
        ck('o‘quvchi (IELTS): «Davom etish» (modul) tugmasi yo‘q', s.locator('#v [data-act="mod"]').count() == 0)
        r = s.evaluate("""()=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups[0];
          return {o:NaStu.isOpen(g,4,'Writing','p1',1),t:NaStu.taught(g,4),adv:NaStu.isAdv(g)}}""")
        ck('o‘quvchi (IELTS): material ochilmaydi', r['adv'] and not r['o'] and not r['t'], r)
        s.evaluate("()=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p='modules';document.body.appendChild(b);b.click();b.remove()}")
        s.wait_for_timeout(400)
        ck('o‘quvchi (IELTS): Modullar sahifasi ochilmaydi', 'Modullar' not in s.locator('#v').inner_text().split('\n')[:6], s.locator('#v').inner_text()[:300])
        for p in ['results', 'group', 'rank', 'words', 'balance', 'home']:
            s.evaluate("(p)=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.appendChild(b);b.click();b.remove()}", p)
            s.wait_for_timeout(300)
        ck('o‘quvchi (IELTS): boshqa bo‘limlar xatosiz', 'IELTS' in s.locator('#v').inner_text(), s.locator('#v').inner_text()[:300])
        ck('o‘quvchi (IELTS): JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
        g = grp('G-In2', {'course': 'Intermediate', 'module': '5-modul', 'part': 'a'})
        s = page(br, {**seed(g), '__session': 'p1'}, 'student')
        ck('o‘quvchi (Intermediate): «Modullar» bo‘limi bor', s.locator('[data-act="nav"][data-p="modules"]').count() >= 1)
        s.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
