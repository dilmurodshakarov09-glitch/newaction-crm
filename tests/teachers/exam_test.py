"""Imtihonlar (Dilmurod, 2026-12-21). Soxta ma'lumot, bulutsiz. Ishga tushirish:  python3 tests/teachers/exam_test.py
- Imtihon 100 ballik: ustoz 100 ballni Grammar/Vocabulary/Reading/Writing/Speaking orasida o'zi taqsimlaydi (jami 100), o'tish balini o'zi yozadi.
- Natija har o'quvchiga skill bo'yicha (jami /100), ustoz tahrirlay oladi; bu ball reytingga kirmaydi, o'quvchida faqat «Imtihonlar» bo'limida.
- Imtihon kuni ustoz «Reyting ballari» bo'limida har o'quvchiga 0–35 reyting bali qo'yadi (shu oy reytingiga qo'shiladi; Turbo'da 2 ga bo'linadi).
- Imtihon kuni Davomatda modul tanlanmaydi — «Imtihon kuni» deb davomat ochiladi, yangi modul/skill ochilmaydi."""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8788
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
# Toshkent sanasi (panel shu sanani ishlatadi)
NOW = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
TODAY = NOW.strftime('%Y-%m-%d')
TOMORROW = (NOW + datetime.timedelta(days=1)).strftime('%Y-%m-%d')
MON = TODAY[:7]
FIRST = MON + '-01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
SN = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
EK = ['Grammar', 'Vocabulary', 'Reading', 'Writing', 'Speaking']
SH = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))"
OUT = "()=>JSON.parse(localStorage.getItem('newActionStudentOutcomesV1')||'{}')"


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def grp(name, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000, 'branch': '21-mikrorayon',
         'course': 'Elementary', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': 'Ingliz tili',
         'startDate': FIRST, 'endDate': '2027-10-06', 'module': '3-modul', 'part': 'a/b', 'skills': {'3': SN}}
    g.update(extra)
    return g


def att(group, score, month=MON):
    return {'id': 'a' + str(abs(hash((group, score, month))))[:8], 'group': group, 'mod': 3, 'sec': 'Reading 1', 'n': 1,
            'score': score, 'max': 10, 'at': month + '-02T10:00:00', 'month': month, 'first': True}


def seed(groups, app=None, outcomes=None):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '21-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}], 'history': []}
    sh = {'groups': groups, 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33', 'pin': '1234'},
                                       {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 34', 'pin': '1234'}],
          'enrollments': [{'id': 'e1', 'group': groups[0]['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}},
                          {'id': 'e2', 'group': groups[0]['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {}}],
          'events': [], 'marketingShares': {}}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}
    if app:
        s['newActionStudentAppV1'] = app
    if outcomes:
        s['newActionStudentOutcomesV1'] = outcomes
    return s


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


def teacher(br, s, gname, tab='Davomat'):
    pg = page(br, s, 'teacher')
    if pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', '90 706 24 21')
        pg.fill('input[name=pin]', '1110')
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(2500)
    pg.locator('button[data-view=groups]').click()
    pg.wait_for_timeout(500)
    pg.locator(f'[data-group="{gname}"]').first.click()
    pg.wait_for_timeout(600)
    tabs(pg, tab)
    return pg


def tabs(pg, tab):
    pg.locator(f'[data-gtab="{tab}"]').first.click()
    pg.wait_for_timeout(600)


def js(pg, fn, arg=None):
    return pg.evaluate("([f,a])=>{try{return (0,eval)('('+f+')')(a)}catch(e){return 'ERR '+e.message}}", [fn, arg])


def has(pg, sel):
    return pg.locator(sel).count() > 0


def fill(pg, sel, v):
    if has(pg, sel):
        pg.locator(sel).first.fill(str(v))
        return True
    return False


def nav(pg, p):
    pg.evaluate("(p)=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.appendChild(b);b.click();b.remove()}", p)
    pg.wait_for_timeout(500)


def jr_pts(pg):
    tabs(pg, 'Jurnal')
    if has(pg, '[data-jrt="pts"]'):
        pg.locator('[data-jrt="pts"]').first.click()
        pg.wait_for_timeout(500)
    return js(pg, """()=>{const o={};document.querySelectorAll('.jr-row').forEach(r=>{const b=r.querySelector('b'),p=r.querySelector('.jr-pt');
        if(b&&p)o[b.textContent.replace(/^\\d+\\.\\s*/,'')]=Number(p.textContent)});return o}""")


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- 1. O'qituvchi: imtihon yaratish (100 ball skillar bo'yicha)
        s0 = seed([grp('EL', {})], {'v10': 1, 'u': {'p1': {'attempts': [att('EL', 10)]}}})
        pg = teacher(br, s0, 'EL', 'Imtihonlar')
        ck('Imtihon formasi: 5 skill bo‘yicha ball katagi', all(has(pg, f'#exam-form input[name="p_{k}"]') for k in EK))
        ck('Imtihon formasi: maksimal ball 100 qat’iy (alohida «max» katagi yo‘q)', not has(pg, '#exam-form input[name=max]'))
        dflt = js(pg, "()=>[...document.querySelectorAll('#exam-form input[name^=p_]')].map(i=>Number(i.value))")
        ck('Imtihon formasi: standart taqsimot jami 100', isinstance(dflt, list) and sum(dflt) == 100, dflt)
        fill(pg, '#exam-form input[name=name]', 'Unit 3 imtihoni')
        fill(pg, '#exam-form input[name=date]', TODAY)
        fill(pg, '#exam-form input[name=pass]', '60')
        for k, v in zip(EK, [30, 20, 20, 15, 20]):     # jami 105 — xato
            fill(pg, f'#exam-form input[name="p_{k}"]', v)
        if has(pg, '#exam-form button[type=submit]'):
            pg.locator('#exam-form button[type=submit]').click()
            pg.wait_for_timeout(500)
        ck('Jami 100 bo‘lmasa imtihon saqlanmaydi', not (pg.evaluate(SH)['groups'][0].get('exams') or []))
        ck('Jami 100 bo‘lmasa xato ko‘rsatiladi', '100' in (pg.locator('#exam-form .form-error').inner_text() if has(pg, '#exam-form .form-error') else ''))
        fill(pg, '#exam-form input[name="p_Speaking"]', 15)
        if has(pg, '#exam-form button[type=submit]'):
            pg.locator('#exam-form button[type=submit]').click()
            pg.wait_for_timeout(600)
        ex = (pg.evaluate(SH)['groups'][0].get('exams') or [{}])[0]
        ck('Imtihon saqlandi: max 100, o‘tish 60, skill taqsimoti', ex.get('max') == 100 and ex.get('pass') == 60 and ex.get('parts') == dict(zip(EK, [30, 20, 20, 15, 15])), ex)
        EID = ex.get('id', 'x')

        # ---------- 2. Natijalar: skill bo'yicha, jami /100, tahrirlanadi, reytingga kirmaydi
        b = pg.locator(f'[data-act="results"][data-id="{EID}"]')
        if b.count():
            b.first.click()
            pg.wait_for_timeout(500)
        ck('Natijalar oynasi: har o‘quvchiga 5 ta skill katagi', all(has(pg, f'dialog input[name="s_p1_{k}"]') for k in EK))
        fill(pg, 'dialog input[name="s_p1_Grammar"]', 31)            # 30 dan oshdi — xato
        for k, v in zip(EK[1:], [18, 15, 10, 12]):
            fill(pg, f'dialog input[name="s_p1_{k}"]', v)
        if has(pg, 'dialog button.button-primary'):
            pg.locator('dialog button.button-primary').first.click()
            pg.wait_for_timeout(400)
        ck('Skill bali taqsimotdan oshsa saqlanmaydi', not (pg.evaluate(OUT).get('finalExams') or []))
        fill(pg, 'dialog input[name="s_p1_Grammar"]', 25)
        tot = pg.locator('dialog [data-ext="p1"]').inner_text() if has(pg, 'dialog [data-ext="p1"]') else ''
        ck('Natijalar oynasi: jami avtomatik (80/100)', '80' in tot, tot)
        if has(pg, 'dialog button.button-primary'):
            pg.locator('dialog button.button-primary').first.click()
            pg.wait_for_timeout(500)
        fx = pg.evaluate(OUT).get('finalExams') or []
        r1 = [x for x in fx if x.get('studentId') == 'p1' and (x.get('attempt') or 1) == 1]
        ck('Natija saqlandi: jami 80/100, skill ballari bilan', r1 and r1[0].get('score') == 80 and r1[0].get('max') == 100
           and r1[0].get('parts') == dict(zip(EK, [25, 18, 15, 10, 12])) and r1[0].get('date') == TODAY, fx)
        ck('Bo‘sh qoldirilgan o‘quvchiga natija yozilmaydi', not [x for x in fx if x.get('studentId') == 'p2'], fx)
        # tahrirlash
        if b.count():
            b.first.click()
            pg.wait_for_timeout(500)
        ck('Tahrirlash: avvalgi ballar oynada', pg.locator('dialog input[name="s_p1_Grammar"]').input_value() == '25' if has(pg, 'dialog input[name="s_p1_Grammar"]') else False)
        fill(pg, 'dialog input[name="s_p1_Writing"]', 5)
        if has(pg, 'dialog button.button-primary'):
            pg.locator('dialog button.button-primary').first.click()
            pg.wait_for_timeout(500)
        fx = pg.evaluate(OUT).get('finalExams') or []
        r1 = [x for x in fx if x.get('studentId') == 'p1' and (x.get('attempt') or 1) == 1]
        ck('Tahrirlash: jami 75 bo‘ldi, takror yozuv yo‘q', len(r1) == 1 and r1[0].get('score') == 75, fx)
        card = pg.locator('#v, body').first.inner_text()
        ck('Imtihon kartasida 75/100 va «o‘tdi»', '75/100' in card and 'o‘tdi' in card.lower(), card[-700:])
        pts = jr_pts(pg)
        ck('100 ballik imtihon reytingga kirmaydi (Jurnal: faqat urinish 10)', isinstance(pts, dict) and pts.get('Oquvchi Bir') == 10, pts)

        # ---------- 3. Reyting ballari: imtihon kuni 0–35 reyting bali
        tabs(pg, 'Reyting ballari')
        sel = f'input[data-er="{EID}|p1"]'
        ck('Reyting ballari: imtihon kuni reyting bali katagi', has(pg, sel))
        if has(pg, sel):
            pg.locator(sel).fill('')
            pg.locator(sel).type('36')
            ck('Reyting bali 35 dan oshmaydi (36 yozilmaydi)', pg.locator(sel).input_value() in ('3', ''), pg.locator(sel).input_value())
            pg.locator(sel).fill('30')
        if has(pg, '[data-ersave]'):
            pg.locator('[data-ersave]').first.click()
            pg.wait_for_timeout(500)
        er = pg.evaluate(OUT).get('examRating') or []
        ck('Reyting bali saqlandi (30, imtihon sanasi, guruh)', any(x.get('examId') == EID and x.get('studentId') == 'p1' and x.get('pts') == 30
                                                                   and x.get('date') == TODAY and x.get('group') == 'EL' for x in er), er)
        ck('100 ballik natija reyting balidan alohida qoldi (75)', [x.get('score') for x in (pg.evaluate(OUT).get('finalExams') or []) if x.get('studentId') == 'p1'] == [75])
        pts = jr_pts(pg)
        ck('Jurnal → Reyting ballari: urinish 10 + imtihon kuni 30 = 40', isinstance(pts, dict) and pts.get('Oquvchi Bir') == 40, pts)

        # ---------- 4. Imtihon kuni: modul tanlanmaydi, yangi bo'lim ochilmaydi
        tabs(pg, 'Davomat')
        if has(pg, f'[data-gdate="{TODAY}"]'):
            pg.locator(f'[data-gdate="{TODAY}"]').first.click()
            pg.wait_for_timeout(500)
        ck('Imtihon kuni: modul tanlovi yo‘q', not has(pg, '#lm-sel'))
        ck('Imtihon kuni: «Imtihon kuni» tugmasi', has(pg, '[data-exday]'))
        g0 = pg.evaluate(SH)['groups'][0]
        if has(pg, '[data-exday]'):
            pg.locator('[data-exday]').first.click()
            pg.wait_for_timeout(600)
        d = pg.evaluate(SH)
        g1 = d['groups'][0]
        ev = [e for e in d['events'] if e.get('type') == 'group-module' and e.get('lessonDate') == TODAY]
        ck('Imtihon kuni: mavzu «Imtihon: …»', ev and ev[-1].get('topic', '').startswith('Imtihon: Unit 3'), ev)
        ck('Imtihon kuni: modul va skillar o‘zgarmadi (yangi bo‘lim ochilmaydi)', g1.get('module') == g0.get('module') and g1.get('skills') == g0.get('skills')
           and g1.get('part') == g0.get('part'), (g0.get('skills'), g1.get('skills')))
        ck('Imtihon kuni: davomat ochildi', pg.locator('[data-mark]').count() == 6)
        # o'quvchi sahifasi (ustozda)
        tabs(pg, 'O‘quvchilar')
        if has(pg, '[data-stu="p1"]'):
            pg.locator('[data-stu="p1"]').first.click()
            pg.wait_for_timeout(500)
        txt = pg.locator('body').inner_text()
        ck('Ustoz: o‘quvchi sahifasida imtihon 75/100 va nomi', '75/100' in txt and 'Unit 3' in txt, txt[-600:])
        for t in ['Jurnal', 'Reyting ballari', 'Imtihonlar', 'Modul', 'Davomat']:
            if has(pg, f'[data-gtab="{t}"]'):
                tabs(pg, t)
        ck('O‘qituvchi: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- 5. Kelajak imtihoni: reyting bali yopiq; boshqa kunda oddiy modul tanlovi
        s1 = seed([grp('EL', {'exams': [{'id': 'eF', 'name': 'Kelajak', 'date': TOMORROW, 'duration': 60, 'max': 100, 'pass': 50,
                                          'parts': dict(zip(EK, [20, 20, 20, 20, 20]))}]})])
        pg = teacher(br, s1, 'EL', 'Reyting ballari')
        ck('Kelajak imtihoni: reyting bali katagi yopiq', has(pg, 'input[data-er="eF|p1"]') and pg.locator('input[data-er="eF|p1"]').is_disabled())
        tabs(pg, 'Davomat')
        if has(pg, f'[data-gdate="{TODAY}"]'):
            pg.locator(f'[data-gdate="{TODAY}"]').first.click()
            pg.wait_for_timeout(400)
        ck('Imtihonsiz kunda modul tanlovi avvalgidek', has(pg, '#lm-sel') and not has(pg, '[data-exday]'))
        ck('Kelajak imtihoni: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- 6. Turbo: imtihon kuni reyting bali ham 2 ga bo'linadi
        s2 = seed([grp('TB', {'course': 'Multilevel Turbo', 'level': 'Elementary', 'exams': [{'id': 'eT', 'name': 'Turbo test', 'date': TODAY, 'duration': 60,
                                                                                             'max': 100, 'pass': 50, 'parts': dict(zip(EK, [20] * 5))}]})],
                  {'v10': 1, 'u': {'p1': {'attempts': [dict(att('TB', 10), lv=1)]}}},
                  {'examRating': [{'examId': 'eT', 'studentId': 'p1', 'group': 'TB', 'date': TODAY, 'pts': 30}]})
        pg = teacher(br, s2, 'TB', 'Reyting ballari')
        txt = pg.locator('body').inner_text()
        ck('Turbo: reyting bali bo‘limida 2 ga bo‘linishi aytilgan', '2 ga bo‘lin' in txt, txt[:600])
        pts = jr_pts(pg)
        ck('Turbo Jurnal: (10 + 30) / 2 = 20', isinstance(pts, dict) and pts.get('Oquvchi Bir') == 20, pts)
        tabs(pg, 'Davomat')
        ck('Turbo imtihon kuni: daraja/modul tanlovi yo‘q', not has(pg, '#lm-sel') and not has(pg, '#lm-lv') and has(pg, '[data-exday]'))
        ck('Turbo: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- 7. O'quvchi: «Imtihonlar» bo'limi, reytingga 100 ballik kirmaydi
        out = {'finalExams': [{'examId': 'e1', 'exam': 'Unit 3 imtihoni', 'studentId': 'p1', 'student': 'Oquvchi Bir', 'group': 'EL', 'date': TODAY, 'month': MON,
                               'score': 75, 'max': 100, 'parts': dict(zip(EK, [25, 18, 15, 5, 12])), 'attempt': 1}],
               'examRating': [{'examId': 'e1', 'studentId': 'p1', 'group': 'EL', 'date': TODAY, 'pts': 30}]}
        exs = [{'id': 'e1', 'name': 'Unit 3 imtihoni', 'date': TODAY, 'duration': 60, 'max': 100, 'pass': 60, 'parts': dict(zip(EK, [30, 20, 20, 15, 15]))},
               {'id': 'e2', 'name': 'Unit 4 imtihoni', 'date': TOMORROW, 'duration': 60, 'max': 100, 'pass': 60, 'parts': dict(zip(EK, [20] * 5))}]
        s3 = {**seed([grp('EL', {'exams': exs})], {'v10': 1, 'u': {'p1': {'attempts': [att('EL', 10)]}}}, out), '__session': 'p1'}
        s = page(br, s3, 'student')
        side = js(s, "()=>[...document.querySelectorAll('#sidenav [data-p]')].map(b=>b.dataset.p)")
        ck('O‘quvchi: menyuda «Imtihonlar» bo‘limi', isinstance(side, list) and 'exams' in side, side)
        nav(s, 'exams')
        txt = s.locator('#v').inner_text()
        ck('Imtihonlar: natija 75/100, o‘tish bali 60, «O‘tdi»', '75/100' in txt and '60' in txt and 'O‘tdi' in txt, txt[:900])
        ck('Imtihonlar: skill bo‘yicha (Grammar 25/30, Writing 5/15)', '25/30' in txt and '5/15' in txt and 'Vocabulary' in txt, txt[:900])
        ck('Imtihonlar: kutilayotgan imtihon ko‘rinadi', 'Unit 4' in txt, txt[:900])
        nav(s, 'results')
        txt = s.locator('#v').inner_text()
        ck('Natijalarim: imtihon bali u yerda ko‘rinmaydi (faqat Imtihonlar bo‘limida)', '75/100' not in txt and '75' not in txt.split('Final')[-1][:40], txt[-500:])
        r = js(s, "()=>window.__naStuT.ptsFirst('p1','EL',window.__naStuT.curM())")
        ck('O‘quvchi reytingi: urinish 10 + imtihon kuni 30 = 40 (100 ballik 75 kirmaydi)', r == 40, r)
        nav(s, 'more')
        ck('Mobil «Yana»da Imtihonlar', has(s, '#v [data-p="exams"]'))
        ck('O‘quvchi: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # Turbo o'quvchi: (10 + 30) / 2 = 20
        out_t = {'examRating': [{'examId': 'eT', 'studentId': 'p1', 'group': 'TB', 'date': TODAY, 'pts': 30}]}
        s4 = {**seed([grp('TB', {'course': 'Multilevel Turbo', 'level': 'Elementary'})], {'v10': 1, 'u': {'p1': {'attempts': [dict(att('TB', 10), lv=1)]}}}, out_t), '__session': 'p1'}
        s = page(br, s4, 'student')
        r = js(s, "()=>window.__naStuT.ptsFirst('p1','TB',window.__naStuT.curM())")
        ck('O‘quvchi (Turbo): (10 + 30) / 2 = 20', r == 20, r)
        s.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
