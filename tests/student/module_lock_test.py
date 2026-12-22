"""Ingliz tili: o'quvchiga faqat ustoz guruhga tanlagan modul ochiq (Dilmurod, 2026-12-21). Soxta ma'lumot, bulutsiz.
Ishga tushirish:  python3 tests/student/module_lock_test.py
Tekshiriladi: tanlangan modul (g.module) ochiq, boshqa hamma modul va daraja yopiq (ustoz ilgari ochgan skillar bo'lsa ham);
Modullar bo'limida faqat o'quvchi darajasigacha bo'lgan darajalar, oldingi darajalar yig'ilgan («Batafsil» bosilganda modullar
qulf bilan); Beginner guruhida «Module 10» emas, ustoz tanlagan modul; modul tanlanmagan bo'lsa hech narsa ochiq emas."""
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
SHARED = {'groups': [grp('I1', 'Intermediate', '5-modul', 'a', all_skills(12)),          # ustoz hamma modul skillarini ochgan
                     grp('B1', 'Beginner', '6-modul', 'c/d', all_skills(10)),
                     grp('B0', 'Beginner', '', '', None),                                  # modul tanlanmagan
                     grp('M1', 'Multilevel Turbo', '3-modul', 'a/b', {'3': ['Grammar', 'Exercises', 'Speaking'], '2': ['Grammar']})],
          'people': [{'id': 'p1', 'name': 'Aziz Intermediate', 'phone': '+998 90 555 13 14', 'pin': '1234'},
                     {'id': 'p2', 'name': 'Bobur Beginner', 'phone': '+998 90 555 13 15', 'pin': '1234'},
                     {'id': 'p3', 'name': 'Sardor Yangi', 'phone': '+998 90 555 13 16', 'pin': '1234'},
                     {'id': 'p4', 'name': 'Malika Multi', 'phone': '+998 90 555 13 17', 'pin': '1234'}],
          'enrollments': [{'id': 'e1', 'group': 'I1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}},
                          {'id': 'e2', 'group': 'B1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {}},
                          {'id': 'e3', 'group': 'B0', 'joined': FIRST, 'status': 'Faol', 'personId': 'p3', 'balance': 0, 'marks': {}},
                          {'id': 'e4', 'group': 'M1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p4', 'balance': 0, 'marks': {}}],
          'events': [], 'marketingShares': {}}
# eski urinishlar (4-modulda) — modulni qayta ochib yubormasligi kerak
APP = {'v10': 1, 'u': {'p1': {'attempts': [{'group': 'I1', 'mod': 4, 'sec': 'Reading', 'score': 8, 'max': 10, 'first': True}]}}}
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


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- Intermediate, ustoz 5-modulni tanlagan
        s = mk(br, {**base, '__session': 'p1'})
        r = s.evaluate("""()=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups.find(x=>x.name==='I1');
          return {o5:NaStu.isOpen(g,5,'Reading','p1',1),o5b:NaStu.isOpen(g,5,'Reading','p1',2),o4:NaStu.isOpen(g,4,'Reading','p1',1),o6:NaStu.isOpen(g,6,'Grammar','p1',1),
                  t5:NaStu.taught(g,5),t4:NaStu.taught(g,4),t1:NaStu.taught(g,1),p4:NaStu.partOpen(g,4,1),p5:NaStu.partOpen(g,5,1)}}""")
        ck('Intermediate: tanlangan 5-modul ochiq (skill, qism)', r['o5'] and r['o5b'] and r['t5'] and r['p5'], r)
        ck('Intermediate: boshqa modullar yopiq (ustoz skillarni ochgan bo‘lsa ham, eski urinish bo‘lsa ham)',
           not r['o4'] and not r['o6'] and not r['t4'] and not r['t1'] and not r['p4'], r)
        txt = main_txt(s)
        ck('bosh sahifa: joriy modul — Module 5', 'Module 5' in txt, txt[:600])
        nav(s, 'modules')
        txt = main_txt(s)
        ck('Modullar: o‘quvchi darajasigacha darajalar ko‘rinadi', all(x in txt for x in ['Beginner', 'Elementary', 'Pre-Intermediate', 'Intermediate']), txt[:900])
        ck('Modullar: keyingi daraja (Upper-Intermediate) ko‘rinmaydi', 'Upper-Intermediate' not in txt, txt[:900])
        d0 = s.locator('details[data-lv="0"]')
        ck('Modullar: oldingi daraja yig‘ilgan (Beginner modullari ko‘rinmaydi)', d0.count() == 1 and not d0.locator('.mcard').first.is_visible(),
           s.evaluate("()=>document.querySelector('details[data-lv=\"0\"]')?.outerHTML?.slice(0,300)"))
        ck('Modullar: Pre-Intermediate ham yig‘ilgan', s.locator('details[data-lv="2"]').count() == 1 and not s.locator('details[data-lv="2"][open]').count())
        btns = s.evaluate("()=>[...document.querySelectorAll('[data-act=\"mod\"]')].map(b=>b.dataset.m+'/'+(b.dataset.p||'')+':'+b.textContent.trim())")
        ck('Modullar: faqat 5-modulda «Ochish» tugmalari (Takrorlash yo‘q)', btns and all(b.startswith('5/') for b in btns) and not any('Takrorlash' in b for b in btns), btns)
        cur = s.locator('[data-lvcur] .mcard[data-m="5"]')
        ck('Modullar: 5-modul kartasi ochiq', cur.count() == 1 and '🔒' not in cur.inner_text().split('\n')[0], cur.inner_text() if cur.count() else 'yo‘q')
        c4 = s.locator('[data-lvcur] .mcard[data-m="4"]')
        ck('Modullar: 4-modul (o‘tilgan) qulf bilan', c4.count() == 1 and '🔒' in c4.inner_text(), c4.inner_text() if c4.count() else 'yo‘q')
        if s.locator('details[data-lv="0"] summary').count():
            s.locator('details[data-lv="0"] summary').click()
            s.wait_for_timeout(300)
        bc = s.locator('details[data-lv="0"] .mcard')
        ck('Batafsil: Beginner 10 ta modul qulf bilan ko‘rinadi', bc.count() == 10 and bc.first.is_visible() and all('🔒' in bc.nth(i).inner_text() for i in range(bc.count())),
           [bc.nth(i).inner_text() for i in range(min(3, bc.count()))])
        ck('Batafsil: Beginner modullarida ochish tugmasi yo‘q', s.locator('details[data-lv="0"] [data-act="mod"]').count() == 0)
        forge(s, {'data-act': 'mod', 'data-m': '4', 'data-p': '1'})
        ck('yopiq 4-modulga kirib bo‘lmaydi', crumb(s) != 'Modul', crumb(s))
        forge(s, {'data-act': 'task', 'data-m': '4', 'data-s': 'Reading', 'data-p': '1'})
        ck('yopiq 4-modul topshirig‘iga kirib bo‘lmaydi', crumb(s) != 'Topshiriq', crumb(s))
        forge(s, {'data-act': 'mod', 'data-m': '5', 'data-p': '1'})
        ck('ochiq 5-modulga kiradi', crumb(s) == 'Modul', crumb(s))
        forge(s, {'data-act': 'task', 'data-m': '5', 'data-s': 'Reading', 'data-p': '1'})
        ck('ochiq 5-modul topshirig‘iga kiradi', crumb(s) == 'Topshiriq', crumb(s))
        ck('Intermediate: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- Beginner, ustoz 6-modulni tanlagan (ilgari «Module 10» ko'rinardi)
        s = mk(br, {**base, '__session': 'p2'})
        txt = main_txt(s)
        ck('Beginner bosh sahifa: Module 6 (10 emas)', 'Module 6' in txt and 'Module 10' not in txt, txt[:600])
        r = s.evaluate("""()=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups.find(x=>x.name==='B1');
          return {o6:NaStu.isOpen(g,6,'Grammar','p2',2),o10:NaStu.isOpen(g,10,'Grammar','p2',1),o1:NaStu.isOpen(g,1,'Grammar','p2',1)}}""")
        ck('Beginner: faqat 6-modul ochiq', r['o6'] and not r['o10'] and not r['o1'], r)
        nav(s, 'modules')
        txt = main_txt(s)
        ck('Beginner Modullar: faqat Beginner darajasi (Elementary yo‘q)', 'Beginner' in txt and 'Elementary' not in txt, txt[:600])
        ck('Beginner Modullar: yig‘ilgan oldingi daraja yo‘q', s.locator('details[data-lv]').count() == 0)
        btns = s.evaluate("()=>[...document.querySelectorAll('[data-act=\"mod\"]')].map(b=>b.dataset.m)")
        ck('Beginner Modullar: faqat 6-modul tugmalari', btns and set(btns) == {'6'}, btns)
        ck('Beginner: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- modul tanlanmagan guruh
        s = mk(br, {**base, '__session': 'p3'})
        txt = main_txt(s)
        ck('modul tanlanmagan: bosh sahifada «Ustoz hali modul ochmagan»', 'modul ochmagan' in txt, txt[:500])
        nav(s, 'modules')
        txt = main_txt(s)
        ck('modul tanlanmagan: Modullar — ochiq modul yo‘q', s.locator('[data-act="mod"]').count() == 0 and 'tanlamagan' in txt, txt[:500])
        ck('modul tanlanmagan: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()

        # ---------- tanlangan modul ichida ustoz ochgan skillar qoidasi saqlanadi (Multilevel/IELTS/Upper endi materialsiz — adv_course_test)
        s = mk(br, {**base, '__session': 'p4'})
        r = s.evaluate("""()=>{const g=JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups.find(x=>x.name==='M1');
          return {g3:NaStu.isOpen(g,3,'Grammar','p4',1),w3:NaStu.isOpen(g,3,'Writing','p4',1),g2:NaStu.isOpen(g,2,'Grammar','p4',1),t2:NaStu.taught(g,2)}}""")
        # Turbo endi ustoz tanlagan daraja qoidasida (daraja belgilanmagan — Beginner): tanlangan modul Beginner guruhidagidek to'liq ochiq (turbo_test)
        ck('Multilevel Turbo (Beginner darajasi): tanlangan 3-modul ochiq', r['g3'] and r['w3'], r)
        ck('Multilevel Turbo: ilgari ochilgan 2-modul endi yopiq', not r['g2'] and not r['t2'], r)
        ck('Multilevel Turbo: JS xato yo‘q', not s.errs, s.errs)
        s.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
