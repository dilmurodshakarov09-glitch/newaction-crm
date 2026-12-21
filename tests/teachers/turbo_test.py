"""Multilevel Turbo (Dilmurod, 2026-12-21): har kuni dars, Beginner → Intermediate. Soxta ma'lumot, bulutsiz.
Ishga tushirish:  python3 tests/teachers/turbo_test.py
O'qituvchi: mavzu qo'lda yozilmaydi — avval Ingliz tili darajasi (Beginner/Elementary/Pre-Intermediate/Intermediate), keyin modul
tanlanadi (Davomat va Modul bo'limida); daraja guruhda `level` bo'lib saqlanadi, daraja almashsa oldingi darajada ochilgan skillar tozalanadi.
O'quvchi: materiallar, Modullar sahifasi va urinishlar shu daraja bo'yicha (boshqa darajadagi shu raqamli modul urinishlari aralashmaydi).
Reyting: «Reyting ballari» / umumiy reytingga ingliz tili ballari 2 ga bo'linib tushadi (30 → 15); skill/modul natijalari to'liq ball."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8785
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
MON = time.strftime('%Y-%m')
FIRST = MON + '-01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
SN = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
SH = "()=>JSON.parse(localStorage.getItem('newActionDirectorSharedV1'))"


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def grp(name, extra):
    g = {'days': ALL, 'name': name, 'room': '1-xona', 'time': '00:00', 'duration': 90, 'price': 480000, 'branch': '21-mikrorayon',
         'course': 'Multilevel Turbo', 'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': 'Ingliz tili',
         'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


def att(mod, sec, score, first, lv=None, month=MON):
    a = {'id': 'a' + str(abs(hash((mod, sec, score, first, lv, month))))[:8], 'group': 'TB', 'mod': mod, 'sec': sec, 'n': 1 if first else 2,
         'score': score, 'max': 10, 'at': month + '-02T10:00:00', 'month': month, 'first': first}
    if lv is not None:
        a['lv'] = lv
    return a


def seed(groups, app=None, outcomes=None):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '21-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}], 'history': []}
    sh = {'groups': groups, 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33', 'pin': '1234'},
                                       {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 34', 'pin': '1234'}],
          'enrollments': [{'id': 'e1', 'group': groups[0]['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}}]
          + ([{'id': 'e2', 'group': groups[1]['name'], 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {}}] if len(groups) > 1 else []),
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


def opts(pg, sel):
    return pg.evaluate("(s)=>[...document.querySelectorAll(s+' option')].filter(o=>o.value).map(o=>o.value)", sel)


def js(pg, fn, arg=None):
    """Sahifada funksiyani bajaradi; xato bo'lsa test osilib qolmasin — 'ERR …' qaytadi."""
    return pg.evaluate("([f,a])=>{try{return (0,eval)('('+f+')')(a)}catch(e){return 'ERR '+e.message}}", [fn, arg])


def pick(pg, sel, val, wait=700):
    if pg.locator(sel).count() and val in opts(pg, sel):
        pg.select_option(sel, val)
        pg.wait_for_timeout(wait)
        return True
    return False


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- O'qituvchi: Davomat — daraja + modul tanlash
        old_sk = {'3': SN, '3cd': SN, '7': SN}       # Beginner'da ochilgan skillar
        app = {'v10': 1, 'u': {'p1': {'attempts': [att(3, 'Reading 1', 10, True), att(3, 'Reading 1', 10, False), att(3, 'Grammar 1', 10, True),
                                                   att(3, 'Reading 1', 6, True, 1)]}}}
        s0 = seed([grp('TB', {'module': '', 'part': '', 'skills': old_sk}), grp('EL', {'course': 'Elementary', 'module': '3-modul', 'part': 'a/b'})], app)
        pg = teacher(br, s0, 'TB')
        ck('Turbo: mavzu qo‘lda yozilmaydi (matn maydoni yo‘q)', pg.locator('#adv-topic').count() == 0)
        ck('Turbo: Daraja tanlovi bor', pg.locator('#lm-lv').count() == 1)
        lv = pg.evaluate("()=>[...document.querySelectorAll('#lm-lv option')].map(o=>o.textContent.trim())")
        ck('Turbo: darajalar Beginner → Intermediate', [x.split(' ')[0] for x in lv] == ['Beginner', 'Elementary', 'Pre-Intermediate', 'Intermediate'], lv)
        ck('Turbo: daraja belgilanmagan bo‘lsa — Beginner', pg.locator('#lm-lv').input_value() == '0' if pg.locator('#lm-lv').count() else False)
        o = opts(pg, '#lm-sel')
        ck('Turbo Beginner: 10 modul × 2 qism', len(o) == 20 and o[0] == '1-1-0' and o[-1] == '10-2-0', o)
        ck('Turbo: modul tanlanmaguncha davomat yopiq', pg.locator('[data-mark]').count() == 0)
        pick(pg, '#lm-lv', '1', 400)
        o = opts(pg, '#lm-sel')
        ck('Turbo Elementary: 12 modul × 2 qism', len(o) == 24 and '3-1-1' in o and o[-1] == '12-2-1', o)
        ck('Turbo: daraja almashganda hali saqlanmaydi', not pg.evaluate(SH)['groups'][0].get('level'))
        pick(pg, '#lm-sel', '3-1-1')
        d = pg.evaluate(SH)
        g = d['groups'][0]
        ck('Turbo: tanlov saqlandi (level/modul/qism)', g.get('level') == 'Elementary' and g.get('module') == '3-modul' and g.get('part') == 'a/b', g)
        ck('Turbo: daraja almashdi — oldingi daraja skillari tozalandi, tanlangani ochildi', g.get('skills') == {'3': SN}, g.get('skills'))
        ev = [e for e in d['events'] if e.get('type') == 'group-module']
        ck('Turbo: dars mavzusi = daraja · modul', ev and ev[-1].get('topic') == 'Elementary · 3 a/b', ev)
        ck('Turbo: modul tanlangach davomat ochildi', pg.locator('[data-mark]').count() == 3)
        ck('Turbo: sana tugmasida daraja va modul', 'Elementary' in pg.locator('.tc-dates').inner_text(), pg.locator('.tc-dates').inner_text()[:300])
        r = js(pg, """()=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups[0];
          return {lv:NaStu.lvIdx(g),t:NaStu.isTurbo(g),rd:NaStu.best('p1',g,3,'Reading'),has:NaStu.has('p1',g,7)}}""")
        ck('Turbo (o‘qituvchi): natijalar shu daraja urinishlaridan (Beginner 10 emas, Elementary 6)', isinstance(r, dict) and r.get('t') and r.get('lv') == 1 and r.get('rd') == 6, r)
        # Modul bo'limi
        tabs(pg, 'Modul')
        txt = pg.locator('body').inner_text()
        ck('Modul bo‘limi: joriy daraja va modul', 'Elementary' in txt and '3 a/b' in txt, txt[:600])
        ck('Modul bo‘limi: Daraja tanlovi joriy darajada', pg.locator('#mod-lv').count() == 1 and pg.locator('#mod-lv').input_value() == '1')
        pick(pg, '#mod-lv', '3', 400)
        o = opts(pg, '#mod-sel')
        ck('Modul bo‘limi: Intermediate qismlari a/b', len(o) == 24 and '5-2-3' in o, o)
        lab = pg.evaluate("()=>[...document.querySelectorAll('#mod-sel option')].map(o=>o.textContent)")
        ck('Modul bo‘limi: Intermediate yorliqlari «5 b»', any(x.startswith('5 b') for x in lab), lab[:12])
        pick(pg, '#mod-sel', '5-2-3')
        d = pg.evaluate(SH)
        g = d['groups'][0]
        ck('Modul bo‘limi: Intermediate 5 b saqlandi', g.get('level') == 'Intermediate' and g.get('module') == '5-modul' and g.get('part') == 'b', g)
        ck('Modul bo‘limi: skillar faqat yangi daraja tanlovida', g.get('skills') == {'5cd': SN}, g.get('skills'))
        ev = [e for e in d['events'] if e.get('type') == 'group-module']
        ck('Modul bo‘limi: hodisa mavzusi «Intermediate · 5 b»', ev and ev[-1].get('topic') == 'Intermediate · 5 b', ev)
        ck('Turbo: Intermediate yakunida ham kurs tanlash so‘ralmaydi', pg.locator('[data-advc]').count() == 0)
        for t in ['Jurnal', 'Reyting ballari', 'Imtihonlar', 'O‘quvchilar', 'Wordlist', 'Tarix', 'Davomat']:
            if pg.locator(f'[data-gtab="{t}"]').count():
                tabs(pg, t)
        ck('Turbo (o‘qituvchi): JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # oddiy (Turbo emas) guruhda daraja tanlovi yo'q
        pg = teacher(br, s0, 'EL')
        ck('Elementary guruh: Daraja tanlovi yo‘q, eski modul ro‘yxati', pg.locator('#lm-lv').count() == 0 and opts(pg, '#lm-sel')[:2] == ['1-1', '1-2'])
        ck('Elementary guruh: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()

        # ---------- O'qituvchi: Jurnal → Reyting ballari 2 ga bo'lingan (internetsiz mahalliy hisob)
        app2 = {'v10': 1, 'u': {'p1': {'attempts': [att(1, 'Reading 1', 10, True, 1), att(1, 'Grammar 1', 10, True, 1), att(1, 'Exercises 1', 10, True, 1),
                                                    att(1, 'Exercises 1', 9, False, 1)]},
                                'p2': {'attempts': [dict(att(1, 'Reading 1', 10, True), group='EL'), dict(att(1, 'Grammar 1', 10, True), group='EL'),
                                                    dict(att(1, 'Exercises 1', 10, True), group='EL')]}}}
        s1 = seed([grp('TB', {'level': 'Elementary', 'module': '1-modul', 'part': 'a/b', 'skills': {'1': SN}}), grp('EL', {'course': 'Elementary', 'module': '1-modul', 'part': 'a/b'})], app2)
        pg = teacher(br, s1, 'TB', 'Jurnal')
        if pg.locator('[data-jrt="pts"]').count():
            pg.locator('[data-jrt="pts"]').first.click()
            pg.wait_for_timeout(500)
        txt = pg.locator('body').inner_text()
        ck('Jurnal (Turbo): Reyting ballari 30 → 15', 'Oquvchi Bir\t15' in txt or 'Oquvchi Bir\n15' in txt or ('Oquvchi Bir' in txt and '15' in txt and '30' not in txt.split('Oquvchi Bir')[-1][:20]), txt[-500:])
        ck('Jurnal (Turbo): izohda 2 ga bo‘linishi aytilgan', '2 ga bo‘lin' in txt, txt[-600:])
        ck('Jurnal: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
        pg = teacher(br, s1, 'EL', 'Jurnal')
        if pg.locator('[data-jrt="pts"]').count():
            pg.locator('[data-jrt="pts"]').first.click()
            pg.wait_for_timeout(500)
        txt = pg.locator('body').inner_text()
        ck('Jurnal (oddiy guruh): ball bo‘linmaydi (30)', 'Oquvchi Ikki' in txt and '30' in txt.split('Oquvchi Ikki')[-1][:20], txt[-400:])
        pg.context.close()

        # ---------- O'quvchi: daraja bo'yicha materiallar, urinishlar, reyting
        app3 = {'v10': 1, 'u': {'p1': {'attempts': [att(3, 'Reading 1', 10, True), att(3, 'Reading 1', 10, False), att(3, 'Reading 1', 10, False),
                                                    att(3, 'Reading 1', 6, True, 1)]}}}
        out = {'examRating': [{'examId': 'x1', 'studentId': 'p1', 'group': 'TB', 'date': MON + '-02', 'pts': 20}]}   # imtihon kuni reyting bali
        s2 = {**seed([grp('TB', {'level': 'Elementary', 'module': '3-modul', 'part': 'a/b', 'skills': {'3': SN}})], app3, out), '__session': 'p1'}
        s = page(br, s2, 'student')
        r = js(s, """()=>{const T=window.__naStuT,g=T.grpOf('TB');return {lv:T.levelOf(g),left:T.left('TB',3,'Reading 1'),best:T.best('TB',3,'Reading'),
            pts:T.ptsFirst('p1','TB',T.curM()),open3:NaStu.isOpen(g,3,'Writing','p1',1),open4:NaStu.isOpen(g,4,'Grammar','p1',1)}}""")
        if not isinstance(r, dict):
            ck('O‘quvchi: hisob funksiyalari ishladi', False, r)
            r = {}
        ck('O‘quvchi (Turbo Elementary): darajasi Elementary', r.get('lv') == 1, r)
        ck('O‘quvchi: Beginner 3-modul urinishlari Elementary 3-modul limitini yemaydi (3 − 1 = 2)', r.get('left') == 2, r)
        ck('O‘quvchi: modul natijasi to‘liq ball, faqat shu daraja (6)', r.get('best') == 6, r)
        ck('O‘quvchi: reyting bali 2 ga bo‘lingan ((10 + 6 + imtihon kuni 20) / 2 = 18)', r.get('pts') == 18, r)
        ck('O‘quvchi: faqat tanlangan modul ochiq', r.get('open3') and not r.get('open4'), r)
        k = js(s, """()=>{const T=window.__naStuT;T.W(T.CT,{items:{'Elementary|3|Grammar 1':{topic:'ELEM-3-G1',qs:[{q:'x',o:['a','b'],a:0}]},'Beginner|3|Grammar 1':{topic:'BEG-3-G1',qs:[{q:'x',o:['a','b'],a:0}]}}});
            const b=T.BK0('Grammar 1',3,'TB');return b&&b.topic}""")
        ck('O‘quvchi: material Elementary darajasidan', k == 'ELEM-3-G1', k)
        s.evaluate("()=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p='modules';document.body.appendChild(b);b.click();b.remove()}")
        s.wait_for_timeout(500)
        txt = s.locator('#v').inner_text()
        ck('O‘quvchi: Modullar sahifasida joriy daraja Elementary, keyingilari yo‘q', 'Elementary' in txt and 'Pre-Intermediate' not in txt, txt[:500])
        s.evaluate("()=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p='group';document.body.appendChild(b);b.click();b.remove()}")
        s.wait_for_timeout(500)
        r2 = js(s, "()=>{const T=window.__naStuT,e=T.D().enrollments.find(x=>x.personId==='p1');return T.mptsM(e,T.curM())}")
        ck('O‘quvchi: «Mening guruhim» Reyting ballari 2 ga bo‘lingan (18)', r2 == 18, r2)
        for p in ['results', 'rank', 'words', 'home']:
            s.evaluate("(p)=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.appendChild(b);b.click();b.remove()}", p)
            s.wait_for_timeout(300)
        txt = s.locator('#v').inner_text()
        h2 = s.locator('#v .road2 h2').first.inner_text() if s.locator('#v .road2 h2').count() else ''
        ck('O‘quvchi: bosh sahifadagi o‘quv yo‘li — Elementary', h2.strip() == 'Elementary', h2 or txt[:500])
        ck('O‘quvchi (Turbo): JS xato yo‘q', not s.errs, s.errs)
        # yangi urinishga daraja (lv) yoziladi
        a = js(s, """()=>{const T=window.__naStuT,g=T.grpOf('TB'),r=T.newRun(g,3,'Grammar 1');r.ans={0:0};const{s,u}=T.U();u.run=r;T.saveS(s);try{T.submit(false)}catch(e){return 'ERR '+e.message}
            const L=T.U().u.attempts;return L[L.length-1]}""")
        ck('O‘quvchi: yangi urinishga daraja yoziladi (lv = 1)', isinstance(a, dict) and a.get('lv') == 1 and a.get('mod') == 3 and a.get('sec') == 'Grammar 1', a)
        ck('O‘quvchi: Turbo navbat kaliti darajali', js(s, "()=>window.__naStuT.tkey('TB',3,'Grammar 1')") == 'TB|1.3|Grammar 1')
        s.context.close()

        # oddiy guruh o'quvchisi: ball bo'linmaydi
        s3 = {**seed([grp('EL', {'course': 'Elementary', 'module': '3-modul', 'part': 'a/b'})],
                     {'v10': 1, 'u': {'p1': {'attempts': [dict(att(3, 'Reading 1', 10, True), group='EL')]}}}, {'examRating': [dict(out['examRating'][0], group='EL')]}), '__session': 'p1'}
        s = page(br, s3, 'student')
        r = js(s, "()=>window.__naStuT.ptsFirst('p1','EL',window.__naStuT.curM())")
        ck('O‘quvchi (oddiy Elementary): reyting bo‘linmaydi (10 + 20 = 30)', r == 30, r)
        s.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
