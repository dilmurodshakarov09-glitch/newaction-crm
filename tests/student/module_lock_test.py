"""Ingliz tili: qaysi modul va qism ochiq (Dilmurod, 2026-12-25). Soxta ma'lumot, bulutsiz.
Ishga tushirish:  python3 tests/student/module_lock_test.py
Qoida: ustoz «5 a/b» ni tanlasa faqat 5-modulning 1-qismi ochiladi (c/d — ikkala qism); o'tgan darslarda ochilgan modullar ochiq
qoladi; darsga kelmagan o'quvchi ham ularni ishlab reyting bali oladi; hali o'tilmagan modullar va oldingi darajalar yopiq.
Teacher.html va student.html dagi NA-OPEN bloki bir xil bo'lishi shart."""
import os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8799
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m') + '-01'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def all_skills(n):
    S = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
    d = {}
    for m in range(1, n + 1):
        d[str(m)] = S
        d[str(m) + 'cd'] = S
    return d


def grp(name, course, module, part, skills):
    return {'days': ['mon', 'wed', 'fri'], 'name': name, 'room': '1', 'time': '10:00', 'price': 1, 'branch': 'Markaz', 'course': course,
            'status': 'Faol', 'teacher': 'Miss Alfiya', 'teacherId': 'T-2', 'capacity': 12, 'direction': 'Ingliz tili', 'startDate': FIRST,
            'endDate': '2027-10-06', 'module': module, 'part': part, 'skills': skills}


REG = {'list': [{'id': 'T-2', 'name': 'Miss Alfiya', 'role': 'O‘qituvchi', 'phone': '+998 90 706 24 22', 'branch': 'Markaz', 'pin': '1111', 'status': 'Faol', 'v': 1}], 'history': []}
SK = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
M = time.strftime('%Y-%m', time.gmtime(time.time() + 5 * 3600))   # Toshkent oyi
N = [0]


def les(group, date, topic, **x):
    N[0] += 1
    return dict({'id': 'ev%d' % N[0], 'type': 'group-module', 'group': group, 'lessonDate': date, 'date': date, 'topic': topic, 'actor': 'Miss Alfiya'}, **x)


def edit(group, date, changes):
    N[0] += 1
    return {'id': 'ev%d' % N[0], 'type': 'group-edit', 'group': group, 'date': date, 'changes': changes}


GROUPS = [grp('E1', 'Elementary', '5-modul', 'a/b', {'3': SK, '4cd': SK, '5': SK}),
          grp('B2', 'Beginner', '2-modul', 'c/d', all_skills(10)),          # «ochilgan» belgisi hamma modulda (eski ommaviy ochish)
          grp('I1', 'Intermediate', '5-modul', 'a', {'4cd': SK, '5': SK}),
          grp('B0', 'Beginner', '', '', None),                              # modul tanlanmagan
          grp('T1', 'Multilevel Turbo', '2-modul', 'a/b', {'1': SK, '2': SK}),
          grp('C1', 'Elementary', '2-modul', 'a/b', {'1': SK, '2': SK}),    # daraja almashgan
          grp('P1', 'Beginner 299,000', '3-modul', 'a/b', {'3': SK}),       # kurs nomida narx
          grp('W1', 'Elementary', '5-modul', 'a/b', {'5': SK, '5cd': SK, '7': SK}),   # ustoz adashib tanlab, to'g'rilagan
          grp('X1', 'Elementary', '4-modul', 'a/b', {'4': SK, '6': SK})]     # ortga qaytgan (6 a/b o'tilgan)
next(g for g in GROUPS if g['name'] == 'T1')['level'] = 'Elementary'
EV = [les('E1', '2026-12-10', '3 a/b'), les('E1', '2026-12-12', '4 c/d'), les('E1', '2026-12-15', 'Imtihon: 1-4 modul', exam='x1'), les('E1', '2026-12-17', '5 a/b'),
      les('B2', '2026-12-16', '1 c/d'), les('B2', '2026-12-18', '3 c/d'), les('B2', '2026-12-21', '2 c/d'),
      les('I1', '2026-12-16', '4 b'), les('I1', '2026-12-18', '5 a'),
      les('T1', '2026-12-20', '7 a/b'), les('T1', '2026-12-21', 'Beginner · 9 a/b'), les('T1', '2026-12-22', 'Beginner · 9 c/d'), les('T1', '2026-12-23', 'Beginner · 10 a/b'),
      les('T1', '2026-12-24', 'Elementary · 1 a/b'), les('T1', '2026-12-25', 'Elementary · 2 a/b'),
      les('C1', '2026-12-10', '9 c/d'), edit('C1', '2026-12-15', 'Nomi: C0 → C1; Kurs: Beginner → Elementary'), edit('C1', '2026-12-18', 'Kurs: Elementary → Elementary 299,000'),
      les('C1', '2026-12-16', '1 c/d'), les('C1', '2026-12-19', '2 a/b'),
      les('P1', '2026-12-24', '3 a/b'),
      les('W1', '2026-12-24', '7 a/b'), les('W1', '2026-12-24', '5 a/b'),
      les('X1', '2026-12-23', '6 a/b'), les('X1', '2026-12-25', '4 a/b')]
PPL = [('p1', 'Aziz Elementary', 'E1'), ('p2', 'Bobur Beginner', 'B2'), ('p3', 'Sardor Yangi', 'B0'), ('p4', 'Malika Turbo', 'T1'), ('p5', 'Dilnoza Intermediate', 'I1'),
       ('p6', 'Kamila Narxli', 'P1'), ('p7', 'Lola Kelgan', 'E1')]
SHARED = {'groups': GROUPS,
          'people': [{'id': i, 'name': n, 'phone': '+998 90 555 13 1' + i[1], 'pin': '1234'} for i, n, _ in PPL],
          # p1 3 a/b darsiga KELMAGAN
          'enrollments': [{'id': 'e' + i, 'group': g, 'joined': '2026-12-01', 'status': 'Faol', 'personId': i, 'balance': 0,
                           'marks': {'2026-12-10': 'absent', '2026-12-12': 'absent'} if i == 'p1' else {'2026-12-10': 'present'}} for i, _, g in PPL],
          'events': EV, 'marketingShares': {}}
# eski urinish (5 c/d — ustoz hali ochmagan qism) uni qayta ochib yubormasligi kerak
APP = {'v10': 1, 'u': {'p1': {'attempts': [{'id': 'o1', 'group': 'E1', 'mod': 5, 'sec': 'Reading 2', 'score': 3, 'max': 5, 'first': True, 'month': '2026-11', 'at': '2026-11-20T10:00:00', 'n': 1}]}}}
base = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SHARED, 'newActionStudentAppV1': APP}


def init_js(s):
    import json
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){if(seed.__session)sessionStorage.setItem('naStudentSession',seed.__session);"
            "for(const k in seed)if(k!=='__session')localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));"
            "sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def mk(br, seed, w=390):
    ctx = br.new_context(viewport={'width': w, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/student.html')
    pg.wait_for_timeout(2500)
    nav(pg, 'home')  # «Kurslarim» dan ingliz tili bosh sahifasiga
    return pg


def nav(pg, p):
    pg.evaluate("(p)=>{const b=document.querySelector('[data-act=\"nav\"][data-p=\"'+p+'\"]');if(b)b.click()}", p)
    pg.wait_for_timeout(500)


def forge(pg, attrs):
    """Sahifada yo'q tugmani yasab bosish (yopiq modulga to'g'ridan-to'g'ri kirishga urinish)."""
    pg.evaluate("(a)=>{const b=document.createElement('button');for(const k in a)b.setAttribute(k,a[k]);document.body.appendChild(b);b.click();b.remove()}", attrs)
    pg.wait_for_timeout(400)


def crumb(pg):
    """Joriy sahifa nomi (sarlavhadagi «Kabinet / …»)."""
    return pg.evaluate("()=>(document.querySelector('#crumb')||{}).textContent||''").replace('Kabinet / ', '')


def main_txt(pg):
    return pg.locator('#v').inner_text()


OPEN = """n=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups.find(x=>x.name===n),o=[];
  for(let m=1;m<=12;m++)for(const p of [1,2]){const a=NaStu.partOpen(g,m,p),b=NaStu.isOpen(g,m,'Reading','p1',p);if(a!==b)return 'partOpen≠isOpen '+m+'/'+p;if(a)o.push(m+(p===1?'a':'c'))}
  return o.join(' ')}"""


def bank(level, m):
    it = {}
    for s in ['Grammar', 'Reading']:
        for p in (1, 2):
            it[f'{level}|{m}|{s} {p}'] = {'topic': f'{level}-{m}-{s}{p}', 'title': f'{level} {m} {s} {p}', 'pass': 'Text', 'max': 5, 'time': 5,
                                          'qs': [{'q': f'Savol {k}', 'o': ['ha', 'yo‘q'], 'a': 0} for k in range(2)]}
    return it


def solve(pg, m, sec, p):
    """Topshiriqni o'quvchidek bajarish: kirish → Boshlash → to'g'ri javoblar → topshirish."""
    forge(pg, {'data-act': 'task', 'data-m': str(m), 'data-s': sec, 'data-p': str(p)})
    if crumb(pg) != 'Topshiriq':
        return 'kirmadi: ' + crumb(pg)
    return pg.evaluate("""([m,s])=>{const T=window.__naStuT,e=T.curEnr(),g=T.grpOf(e.group),r=T.newRun(g,m,s);r.ans={0:0,1:0};const x=T.U();x.u.run=r;T.saveS(x.s);
      try{T.submit(false)}catch(err){return 'ERR '+err.message}const L=T.U().u.attempts;return L[L.length-1]}""", [m, f'{sec} {p}'])


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- qoida: har guruhda aynan qaysi qismlar ochiq
        s = mk(br, {**base, '__session': 'p1'})
        for g, want, why in [
                ('E1', '3a 4a 4c 5a', '5 a/b tanlangan: 5-modulning faqat 1-qismi; o‘tilgan 3 a/b va 4 c/d ochiq qoladi; imtihon kuni hech narsa ochmaydi'),
                ('B2', '1a 1c 2a 2c 3a 3c', 'hamma modulda «ochilgan» belgisi bo‘lsa ham 4–10 modullar yopiq (o‘tilmagan)'),
                ('I1', '4a 4c 5a', 'Intermediate a/b belgilari (4 b, 5 a)'),
                ('B0', '', 'modul tanlanmagan: hech narsa ochiq emas'),
                ('T1', '1a 2a', 'Turbo: faqat joriy daraja (Elementary) modullari; darajasiz eski yozuv hisobga olinmaydi'),
                ('C1', '1a 1c 2a', 'guruh darajasi almashgan: oldingi darajadagi «9 c/d» yangi darajada ochilmaydi; narx o‘zgarishi tarixni kesmaydi'),
                ('P1', '3a', 'kurs nomida narx bor guruh'),
                ('W1', '5a', 'adashib tanlangan 7 a/b (o‘sha kuni 5 a/b ga to‘g‘rilangan) ochiq qolmaydi'),
                ('X1', '4a 6a', 'ustoz ortga qaytgan: o‘tilgan 6 a/b ham ochiq')]:
            r = s.evaluate(OPEN, g)
            ck(f'{g}: {why}', r == want, f'kutilgan «{want}», chiqdi «{r}»')

        # ---------- Elementary o'quvchisi: bosh sahifa va Modullar
        txt = main_txt(s)
        ck('bosh sahifa: joriy modul — Module 5', 'Module 5' in txt, txt[:600])
        nav(s, 'modules')
        txt = main_txt(s)
        ck('Modullar: keyingi daraja ko‘rinmaydi', 'Pre-Intermediate' not in txt, txt[:900])
        ck('Modullar: izohda o‘tilgan modullar ochiqligi va ball aytilgan', 'kelmagan' in txt and 'reyting' in txt.lower() and 'Faqat ustoz tanlagan modul ochiq' not in txt, txt[:500])
        d0 = s.locator('details[data-lv="0"]')
        ck('Modullar: oldingi daraja (Beginner) yig‘ilgan', d0.count() == 1 and not d0.locator('.mcard').first.is_visible())
        btns = s.evaluate("()=>[...document.querySelectorAll('[data-lvcur] [data-act=\"mod\"]')].map(b=>b.dataset.m+'/'+b.dataset.p)")
        ck('Modullar: «Ochish» faqat ochiq qismlarda', btns == ['3/1', '4/1', '4/2', '5/1'], btns)
        c5 = s.locator('[data-lvcur] .mcard[data-m="5"]')
        ck('Modullar: 5-modul kartasida c/d qulf bilan', c5.count() == 1 and '5 c/d' in c5.inner_text() and '🔒' in c5.inner_text().split('5 c/d')[1] and '🔒' not in c5.inner_text().split('5 c/d')[0], c5.inner_text())
        c1 = s.locator('[data-lvcur] .mcard[data-m="1"]')
        ck('Modullar: ustoz ochmagan 1-modul qulf bilan', c1.count() == 1 and '🔒' in c1.inner_text(), c1.inner_text() if c1.count() else 'yo‘q')
        s.locator('details[data-lv="0"] summary').click()
        s.wait_for_timeout(300)
        bc = s.locator('details[data-lv="0"] .mcard')
        ck('Batafsil: oldingi daraja modullari qulf bilan', bc.count() == 10 and all('🔒' in bc.nth(i).inner_text() for i in range(bc.count())) and s.locator('details[data-lv="0"] [data-act="mod"]').count() == 0)

        # yopiq qismga kirib bo'lmaydi, ochiqlariga kiradi
        for m, p in [('5', '2'), ('1', '1'), ('6', '1'), ('3', '2')]:
            nav(s, 'modules')
            forge(s, {'data-act': 'mod', 'data-m': m, 'data-p': p})
            a = crumb(s)
            nav(s, 'modules')
            forge(s, {'data-act': 'task', 'data-m': m, 'data-s': 'Reading', 'data-p': p})
            ck(f'yopiq {m}-modul {p}-qismga kirib bo‘lmaydi (modul ham, topshiriq ham)', a == 'Modullar' and crumb(s) == 'Modullar', (a, crumb(s)))
        nav(s, 'modules')
        s.locator('[data-lvcur] [data-act="mod"][data-m="4"][data-p="2"]').click()
        s.wait_for_timeout(300)
        ck('o‘tilgan 4 c/d ochiladi', crumb(s) == 'Modul' and 'MODULE 4 · C/D' in main_txt(s).upper(), main_txt(s)[:200])
        nav(s, 'home')
        s.locator('#v [data-act="mod"][data-m="5"]').first.click()
        s.wait_for_timeout(300)
        t5 = main_txt(s)
        ck('bosh sahifadan «Davom etish» 5 a/b ga olib kiradi (avval 4 c/d ochilgan bo‘lsa ham)', crumb(s) == 'Modul' and '(1-DARS · PART 1)' in t5.upper(), t5[:200])
        s.locator('#v .seg [data-p="2"]').click()
        s.wait_for_timeout(300)
        ck('modul ichida c/d ga o‘tkazmaydi va qulf ko‘rinadi', '(1-DARS · PART 1)' in main_txt(s).upper() and '🔒' in s.locator('#v .seg [data-p="2"]').inner_text(), main_txt(s)[:200])

        # ---------- darsga kelmagan o'quvchi o'tilgan modulni ishlaydi → reyting bali
        s.evaluate("it=>{const T=window.__naStuT;T.W(T.CT,{items:it})}", {**bank('Elementary', 3), **bank('Elementary', 5), **bank('Beginner', 9), **bank('Beginner', 3)})
        b0 = s.evaluate("()=>{const T=window.__naStuT;return T.ptsFirst('p1','E1',T.curM())}")
        a = solve(s, 3, 'Reading', 1)
        b1 = s.evaluate("()=>{const T=window.__naStuT;return T.ptsFirst('p1','E1',T.curM())}")
        ck('darsga kelmagan o‘quvchi 3 a/b ni ishladi: birinchi urinish, shu oy', isinstance(a, dict) and a.get('first') is True and a.get('month') == M and a.get('mod') == 3 and a.get('score') == 5, a)
        ck('ball umumiy reytingga qo‘shildi (0 → 5)', b0 == 0 and b1 == 5, (b0, b1))
        ck('natija oynasida «reytingga hisoblanadi»', 'reytingga hisoblanadi' in main_txt(s), main_txt(s)[:300])
        a = solve(s, 3, 'Reading', 1)
        ck('ikkinchi urinish reytingga qo‘shilmaydi', isinstance(a, dict) and a.get('first') is False and s.evaluate("()=>{const T=window.__naStuT;return T.ptsFirst('p1','E1',T.curM())}") == 5, a)
        nav(s, 'group')
        ck('«Mening guruhim»: shu oy bali ko‘rinadi', '5' in main_txt(s) and not s.errs, s.errs)
        nav(s, 'results')
        ck('Natijalarim: 3-modul bali', 'M3' in main_txt(s) and not s.errs, main_txt(s)[:300])
        ck('Elementary: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- Beginner
        s = mk(br, {**base, '__session': 'p2'})
        txt = main_txt(s)
        ck('Beginner bosh sahifa: Module 2', 'Module 2' in txt and 'Module 10' not in txt, txt[:600])
        nav(s, 'modules')
        btns = s.evaluate("()=>[...document.querySelectorAll('[data-lvcur] [data-act=\"mod\"]')].map(b=>b.dataset.m+'/'+b.dataset.p)")
        ck('Beginner Modullar: 1, 2, 3-modullar (oldinga ketgan 3 ham o‘tilgan)', btns == ['1/1', '1/2', '2/1', '2/2', '3/1', '3/2'], btns)
        nav(s, 'results')
        ck('Beginner Natijalarim: oldinga o‘tilgan 3-modul ham jadvalda', 'M3' in main_txt(s), main_txt(s)[:300])
        ck('Beginner: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- modul tanlanmagan guruh
        s = mk(br, {**base, '__session': 'p3'})
        ck('modul tanlanmagan: bosh sahifada «Ustoz hali modul ochmagan»', 'modul ochmagan' in main_txt(s), main_txt(s)[:500])
        nav(s, 'modules')
        ck('modul tanlanmagan: Modullar — ochiq modul yo‘q', s.locator('[data-act="mod"]').count() == 0 and 'tanlamagan' in main_txt(s), main_txt(s)[:500])
        ck('modul tanlanmagan: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- Turbo: daraja almashgandan keyin oldingi darajada o'tilgan modullar ham ochiq qoladi
        s = mk(br, {**base, '__session': 'p4'})
        s.evaluate("it=>{const T=window.__naStuT;T.W(T.CT,{items:it})}", {**bank('Beginner', 9), **bank('Elementary', 9), **bank('Elementary', 1)})
        nav(s, 'modules')
        cur = s.evaluate("()=>[...document.querySelectorAll('[data-lvcur] [data-act=\"mod\"]')].map(b=>b.dataset.m+'/'+b.dataset.p)")
        ck('Turbo: joriy daraja (Elementary) 1 a/b va 2 a/b', cur == ['1/1', '2/1'], cur)
        prv = s.evaluate("()=>[...document.querySelectorAll('details[data-lv=\"0\"] [data-act=\"mod\"]')].map(b=>b.dataset.lv+':'+b.dataset.m+'/'+b.dataset.p)")
        ck('Turbo: oldingi daraja (Beginner) 9 a/b, 9 c/d, 10 a/b ham ochiq', prv == ['0:9/1', '0:9/2', '0:10/1'], prv)
        s.locator('details[data-lv="0"] summary').click()
        s.locator('details[data-lv="0"] [data-act="mod"][data-m="9"][data-p="1"]').click()
        s.wait_for_timeout(300)
        t = main_txt(s)
        ck('Turbo: Beginner 9 a/b sahifasi ochildi', crumb(s) == 'Modul' and 'BEGINNER · MODULE 9' in t.upper(), t[:200])
        s.locator('#v .sec[data-s="Reading"]').click()
        s.wait_for_timeout(300)
        t = main_txt(s)
        ck('Turbo: topshiriq Beginner bankidan', crumb(s) == 'Topshiriq' and s.evaluate("()=>window.__naStuT.BK0('Reading 1',9,'T1').topic") == 'Beginner-9-Reading1', t[:200])
        a = solve(s, 9, 'Reading', 1)
        ck('Turbo: urinish Beginner darajasiga yozildi (lv 0), birinchi urinish', isinstance(a, dict) and a.get('lv', 0) == 0 and a.get('mod') == 9 and a.get('first') is True and a.get('score') == 5, a)
        ck('Turbo: reytingga yarmi (5 → 2.5)', s.evaluate("()=>{const T=window.__naStuT;return T.ptsFirst('p4','T1',T.curM())}") == 2.5)
        s.locator('#v .btn[data-act="mod"]').last.click()
        s.wait_for_timeout(300)
        t = main_txt(s)
        ck('Turbo: «Modulga qaytish» Beginner 9-modulida qoldiradi', 'BEGINNER · MODULE 9' in t.upper() and 'Joriy ball: 5/70' in t, t[:300])
        nav(s, 'home')
        t = main_txt(s)
        ck('Turbo: bosh sahifa yana joriy darajada (Elementary, Module 2)', 'Module 2' in t and 'Elementary' in t and s.evaluate("()=>window.__naStuT.grpOf('T1').level") == 'Elementary', t[:300])
        # tugallanmagan urinish boshqa darajadagi sahifada vaqti tugasa ham o'z darajasiga yoziladi
        a = s.evaluate("""()=>{const T=window.__naStuT;document.querySelector('[data-act="nav"][data-p="modules"]').click();document.querySelector('details[data-lv="0"] [data-act="mod"][data-m="9"][data-p="2"]').click();
          const g=T.grpOf('T1'),r=T.newRun(g,9,'Reading 2');r.ans={0:0,1:0};const x=T.U();x.u.run=r;T.saveS(x.s);
          document.querySelector('[data-act="nav"][data-p="home"]').click();try{T.submit(true)}catch(e){return 'ERR '+e.message}const L=T.U().u.attempts;return L[L.length-1]}""")
        ck('Turbo: boshqa sahifada topshirilgan urinish ham o‘z darajasida (Beginner)', isinstance(a, dict) and a.get('lv', 0) == 0 and a.get('sec') == 'Reading 2' and a.get('score') == 5, a)
        ck('Turbo: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- kurs nomida narx: materiallar darajaniki
        s = mk(br, {**base, '__session': 'p6'})
        s.evaluate("it=>{const T=window.__naStuT;T.W(T.CT,{items:it})}", bank('Beginner', 3))
        r = s.evaluate("()=>{const T=window.__naStuT,b=T.BK0('Reading 1',3,'P1');return {t:b&&b.topic,lv:T.levelOf(T.grpOf('P1'))}}")
        ck('«Beginner 299,000» guruhida Beginner materiallari chiqadi', r['t'] == 'Beginner-3-Reading1' and r['lv'] == 0, r)
        ck('«Beginner 299,000»: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
    finally:
        br.close()
        srv.terminate()

# ---------- teacher.html va student.html dagi qoida bir xil
blk = lambda f: open(os.path.join(REPO, f), encoding='utf-8').read().split('/*NA-OPEN-BEGIN*/')[-1].split('/*NA-OPEN-END*/')[0]
ck('NA-OPEN bloki teacher.html va student.html da aynan bir xil', len(blk('teacher.html')) < 5000 and blk('teacher.html') == blk('student.html'))
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
