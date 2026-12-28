"""Upper-Intermediate/Multilevel/IELTS: ustoz «Reyting ballari»da har darsga 0–35 ball qo'yadi (Dilmurod, 2026-12-22). Soxta ma'lumot.
Ishga tushirish: python3 tests/teachers/lesson_rating_test.py"""
import datetime, json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8806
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


M = time.strftime('%Y-%m'); TD = time.strftime('%Y-%m-%d'); D1, D2 = (M + '-01', M + '-02'); OUT = "()=>JSON.parse(localStorage.getItem('newActionStudentOutcomesV1')||'{}')"


def data(course, marks, out=None, exams=None, extra=None):
    s = seed(grp('U-1', dict({'course': course, 'module': 'Unit 4', 'exams': exams or []}, **(extra or {}))), [{'id': 'v1', 'type': 'group-module', 'group': 'U-1', 'lessonDate': D1, 'date': D1, 'topic': 'Unit 4 · Writing'}])
    d = s['newActionDirectorSharedV1']; d['people'].append({'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 34'}); d['people'][0]['directions'] = ['Ingliz tili']
    d['enrollments'][0]['marks'] = marks; d['enrollments'].append({'id': 'e2', 'group': 'U-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {D1: 'absent'}})
    if out: s['newActionStudentOutcomesV1'] = out
    return s


def tch(br, s):
    pg = page(br, s, 'teacher')
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21'); pg.fill('input[name=pin]', '1110'); pg.locator('button:visible:has-text("Kirish")').first.click(); pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click(); pg.wait_for_timeout(500); pg.locator('[data-group="U-1"]').first.click(); pg.wait_for_timeout(600)
    pg.locator('[data-gtab="Ball"]').first.click(); pg.wait_for_timeout(500)
    return pg


cell = lambda pg, p, d: pg.locator(f'input[data-av="{p}|{d}"]')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for c in ['Upper-Intermediate', 'Multilevel', 'IELTS']:
            pg = tch(br, data(c, {D1: 'present', D2: 'late'}))
            ck(c + ': ball kataklari bor, imtihon bo‘sh bloki yo‘q', cell(pg, 'p1', D1).count() == 1 and pg.locator('.er-box').count() == 0)
            ck(c + ': faqat davomatda kelganga', cell(pg, 'p1', D1).is_enabled() and (D2 > TD or cell(pg, 'p1', D2).is_enabled()) and not cell(pg, 'p2', D1).is_enabled() and not cell(pg, 'p2', D2).is_enabled())
            x = cell(pg, 'p1', D1); x.click(); x.type('36'); ck(c + ': 35 dan katta yozilmaydi', x.input_value() == '3', x.input_value())
            x.fill(''); x.type('35'); pg.locator('[data-avsave]').click(); pg.wait_for_timeout(500)
            r = pg.evaluate(OUT).get('examRating')
            ck(c + ': saqlandi', r and len(r) == 1 and r[0]['pts'] == 35 and r[0]['lesson'] and r[0]['group'] == 'U-1' and r[0]['date'] == D1 and r[0]['studentId'] == 'p1', r)
            pg.locator('[data-avsave]').click(); pg.wait_for_timeout(400); ck(c + ': qayta saqlash ikkilantirmaydi', len(pg.evaluate(OUT)['examRating']) == 1 and pg.locator('[data-avbox] tbody tr').first.locator('td').last.inner_text() == '35')
            if c == 'IELTS': pg.screenshot(path='/tmp/av_t.png')
            pg.locator('[data-gtab="Jurnal"]').click(); pg.wait_for_timeout(400); pg.locator('[data-jrt=pts]').click(); pg.wait_for_timeout(400)
            ck(c + ': Jurnalda kunlik ball va mavzu', pg.locator('.jr-tb .jr-v').inner_text() == '35' and 'unit 4 · writing' in pg.locator('.jr-tb thead').inner_text().lower(), pg.locator('.jr-tb').inner_text()[:200])
            pg.locator('[data-gtab="Ball"]').click(); pg.wait_for_timeout(400); cell(pg, 'p1', D1).fill(''); pg.locator('[data-avsave]').click(); pg.wait_for_timeout(400)
            ck(c + ': bo‘shatilsa o‘chadi', pg.evaluate(OUT)['examRating'] == [])
            ck(c + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        # imtihon kuni: ball imtihon blokida, jadvalda qayta so'ralmaydi
        ex = [{'id': 'x1', 'name': 'Mock', 'date': D1, 'duration': 60, 'max': 100, 'pass': 60, 'parts': {'Reading': 50, 'Writing': 50}}]
        er = {'examId': 'x1', 'studentId': 'p1', 'group': 'U-1', 'date': D1, 'pts': 30}
        pg = tch(br, data('IELTS', {D1: 'present'}, {'examRating': [er]}, ex))
        ck('Imtihon kuni: katak yo‘q, bali ko‘rinadi, blok bor', cell(pg, 'p1', D1).count() == 0 and pg.locator('.er-box').count() == 1 and '30' in pg.locator('[data-avbox] tbody tr').first.inner_text())
        ck('Imtihon: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        # eslatma: dars tugagach 10 daqiqadan keyin, ball qo'yilmagan bo'lsa (22.12.2026 dan oldingi darslar uchun emas)
        def notes(pg):
            pg.locator('.mm-bell').first.click(); pg.wait_for_timeout(400); t = pg.locator('dialog[open]').last.inner_text(); pg.keyboard.press('Escape'); return t
        now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5); T = now.strftime('%Y-%m-%d')
        for nm, course, marks, out, x, want in [('IELTS: bugungi ballsiz dars', 'IELTS', {T: 'present'}, None, {}, True), ('Multilevel: ball qo‘yilgan', 'Multilevel', {T: 'present'}, {'examRating': [dict(er, lesson=True, examId='dars:' + T, date=T)]}, {}, False),
                                       ('IELTS: imtihon bali qo‘yilgan', 'IELTS', {T: 'late'}, {'examRating': [dict(er, date=T)]}, {}, False), ('IELTS: o‘quvchi kelmagan', 'IELTS', {T: 'absent'}, None, {}, False),
                                       ('IELTS: qoidadan oldingi dars', 'IELTS', {'2026-12-21': 'present'}, None, {}, False), ('Upper: dars hali tugamagan', 'Upper-Intermediate', {T: 'present'}, None, {'time': now.strftime('%H:%M')}, False),
                                       ('Elementary: eslatma yo‘q', 'Elementary', {T: 'present'}, None, {'module': '3-modul'}, False)]:
            s = data(course, marks, out, extra=dict({'duration': 1, 'startDate': '2026-12-01'}, **x)); s['newActionDirectorSharedV1']['enrollments'][0]['joined'] = '2026-12-01'
            if x.get('time'): s['newActionDirectorSharedV1']['groups'][0]['duration'] = 90
            pg = tch(br, s); pg.wait_for_timeout(1200); al = pg.locator('.k-alert').count()
            ck('Eslatma — ' + nm, (al == 1) == want and ('U-1 — ball qo‘yilmagan' in notes(pg)) == want, al)
            if want: pg.locator('[data-kal-go]').click(); pg.wait_for_timeout(500); ck('Eslatma bosilsa ball jadvali ochiladi', cell(pg, 'p1', T).count() == 1)
            ck('Eslatma — ' + nm + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        # boshqa ingliz guruhlari o'zgarmagan
        for c in ['Elementary', 'Multilevel Turbo']:
            pg = tch(br, data(c, {D1: 'present'}, extra={'module': '3-modul'})); ck(c + ': qo‘lda ball yo‘q (avvalgidek)', pg.locator('[data-avbox]').count() == 0 and pg.locator('[data-ballbox]').count() == 1 and [pg.locator('[data-gtab="Modul bali"]').click(), pg.locator('#rt-mod').count()][1] == 1 and not pg.errs, pg.errs); pg.context.close()
        # o'quvchi
        out = {'examRating': [{'id': 'L1', 'lesson': True, 'examId': 'dars:' + D2, 'studentId': 'p1', 'group': 'U-1', 'date': D2, 'pts': 28}, er, dict(er, studentId='p2', pts=11), dict(er, group='Boshqa', pts=9, date=D2)]}
        s = data('Multilevel', {D1: 'present', D2: 'late'}, out); s['__session'] = 'p1'; pg = page(br, s, 'student')
        pg.evaluate("()=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p='results';document.body.append(b);b.click();b.remove()}"); pg.wait_for_timeout(500)
        v = pg.locator('#v'); d = lambda x: pg.inner_text(f'[data-man-day="{x}"]')
        ck('O‘quvchi: kunlik baholar, imtihon belgisi, mavzu', '28/35' in d(D2) and '30/35' in d(D1) and 'Imtihon kuni' in d(D1) and 'Unit 4' in d(D1), (d(D1), d(D2)))
        ck('O‘quvchi: jami 58, bo‘sh modul jadvali yo‘q', pg.inner_text('[data-man-sum]').startswith('58') and 'Holat' not in v.inner_text())
        pg.screenshot(path='/tmp/av_s.png'); ck('O‘quvchi: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
