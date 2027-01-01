"""Xodimlar reytingi: qo'lda kiritilgan oy (dekabr 2026) va oy boshida hammaga 100 ball (2027-yanvardan). Dilmurod, 2027-01-01.
Soxta xodimlar, soxta vaqt; haqiqiy Supabase'ga ulanmaydi.   python3 tests/rating/manual_month_test.py
1) newActionRatingManualV1 dagi oy avtomatik hisob o'rniga chiqadi, qotgan: davomat/jarima/guruh o'zgarsa ham o'zgarmaydi;
   ro'yxatda yo'q xodim 0, kutilayotgani «kutilmoqda», jami mezonlar yig'indisidan farq qilishi mumkin (t);
2) yanvar: birinchi ish kunigacha hammada 100, keyin onlayn; joriy oyda ma'lumoti yo'q mezon to'liq, oy tugagach odatdagi hisob;
3) o'qituvchi va supporter paneli ham shuni ko'rsatadi; eski kodli ochiq panel yozgan `rows` bunga ta'sir qilmaydi."""
import copy, datetime, json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8837
SHOT = os.environ.get('SHOT')
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def st(i, name, role, br, ph, pin='9001'):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1}


O = 'O‘qituvchi'
REG = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 01'),
                st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03'),
                st('T-1', 'Sinov Bir', O, '26-mikrorayon', '+998 90 706 24 21', '1110'),
                st('T-2', 'Sinov Ikki', O, '21-mikrorayon', '+998 90 706 24 22'),
                st('T-3', 'Sinov Uch', O, '26-mikrorayon', '+998 90 706 24 25', '1113'),
                st('T-4', 'Sinov Tort', O, '26-mikrorayon', '+998 90 706 24 26'),
                st('A-1', 'Sinov Admin', 'Administrator', '26-mikrorayon', '+998 90 706 24 23'),
                st('S-1', 'Sinov Supporter', 'Supporter', '26-mikrorayon', '+998 90 706 24 24', '1114')], 'history': []}
G = [{'days': ['tue', 'thu', 'sat'], 'name': 'A 169.1', 'room': '4-xona', 'time': '10:30', 'price': 480000, 'branch': '26-mikrorayon',
      'course': 'A1', 'status': 'Faol', 'teacher': 'Sinov Bir', 'teacherId': 'T-1', 'capacity': 40, 'direction': 'Turk tili', 'startDate': '2026-12-01', 'endDate': '2027-10-06'}]
SHARED = {'groups': G, 'people': [{'id': 'p%d' % i, 'name': 'Oquvchi %d' % i} for i in range(30)],
          'enrollments': [{'id': 'e%d' % i, 'group': 'A 169.1', 'joined': '2026-12-01', 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}} for i in range(30)],
          'events': [], 'marketingShares': {}}
HOL = [{'date': '2027-01-01', 'note': 'Yangi yil'}, {'date': '2027-01-02', 'note': 'Bayram'}, {'date': '2027-01-03', 'note': 'Bayram'}]
ATT = {'records': {'T-1|2026-12-01': {'in1': '09:30', 'out1': '13:00'}, 'A-1|2026-12-01': {'in1': '09:30', 'out1': '13:00'},
                   'S-1|2026-12-01': {'in1': '09:30', 'out1': '13:00'}}, 'schedules': {}, 'history': []}
RAT = {'realV': 1, 'awards': [], 'adminPenalties': [], 'supporterEntries': {}, 'supporterRoadmapPenalties': [], 'teacherRoadmap': [],
       'teacherDiscipline': [{'id': 'x1', 'key': 'T-1', 'name': 'Sinov Bir', 'month': '2026-12', 'points': 3, 'reason': 'eski jarima', 'actor': 'Admin'}]}
MAN = {'2026-12': {'at': '2027-01-01T14:00:00Z', 'by': 'Direktor', 'rows': {
    'T-1': {'p': [19, 30, 6, 20, 13]}, 'T-2': {'p': [20, 28, 10, 20, 14], 't': 95}, 'T-3': {'wait': 1},
    'A-1': {'p': [28, 30, 20, 15]}, 'S-1': {'p': [26, 30, 30, 10]}}}}
EXP = {'T-1': 88, 'T-2': 95, 'T-3': 0, 'T-4': 0, 'A-1': 93, 'S-1': 96}
NAME = {x['id']: x['name'] for x in REG['list']}
BASE = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SHARED, 'newActionAttendanceV2': ATT,
        'newActionDirectorRatingDemoV1': RAT, 'newActionRatingManualV1': MAN, 'newActionHolidaysV1': HOL,
        'newActionDirectorSettingsDemoV1': {'rooms': [], 'courses': [], 'holidays': HOL}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "if(seed.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def page(br, panel, seed, now, mobile=False):
    ctx = br.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.set_default_timeout(5000)
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append((str(e) + ' ' + (e.stack or '')[:300])))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.clock.install(time=now)
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(1500)
    return pg


def publish(pg):
    pg.evaluate("()=>document.dispatchEvent(new CustomEvent('director:data-changed'))")
    pg.clock.run_for(4000)
    pg.wait_for_timeout(300)
    return pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionStaffRatingPubV1')||'null')") or {'months': {}}


TBL = """()=>Object.fromEntries([...document.querySelectorAll('#r-rows tr')].filter(t=>t.querySelector('[data-person]')).map(t=>[t.querySelector('[data-person]').textContent.trim(),(t.querySelector('.rt-tot b')||t.querySelector('.rating-score')).textContent.trim()]))"""
OVR = """()=>Object.fromEntries([...document.querySelectorAll('#r-overall tbody tr')].map(t=>[t.cells[1].textContent.trim(),[...t.cells].slice(4).map(c=>c.textContent.trim())]))"""


def month(pg, m):
    pg.select_option('#r-month', m)
    pg.wait_for_timeout(200)
    return pg.evaluate(TBL)


def detail(pg, name):
    pg.evaluate("n=>[...document.querySelectorAll('#r-rows [data-person]')].find(b=>b.textContent.trim()===n).click()", name)
    pg.wait_for_timeout(200)
    t = pg.locator('dialog.rating-dialog').inner_text()
    pg.evaluate("()=>document.querySelector('dialog.rating-dialog').close()")
    return t


def rows(pub, m):
    return {k: v for k, v in ((pub['months'].get(m) or {}).get('r2') or {}).items()}


def login(pg, ph, pin):
    if pg.locator('input[name=phone]').count() and pg.locator('input[name=phone]').first.is_visible():
        pg.fill('input[name=phone]', ph)
        pg.fill('input[name=pin]', pin)
        pg.locator('button:visible:has-text("Kirish")').first.click()
        pg.wait_for_timeout(1500)


def staff_rank(pg):
    if pg.locator('button[data-view=rating]').count():  # supporter
        pg.evaluate("()=>document.querySelector('button[data-view=rating]').click()"); pg.wait_for_timeout(300)
        return
    pg.locator('button[data-view=more]').click(); pg.wait_for_timeout(300)
    pg.locator('[data-go=rank]').first.click(); pg.wait_for_timeout(300)
    if pg.locator('[data-tab="rank:staff"]').count():
        pg.locator('[data-tab="rank:staff"]').first.click(); pg.wait_for_timeout(300)


CARDS = """()=>Object.fromEntries([...document.querySelectorAll('#nr-root .nr-card')].map(c=>[c.querySelector('.nr-nm b').textContent.replace(' · siz','').trim(),c.querySelector('.nr-sc').textContent.trim()]))"""
U = datetime.timezone.utc
HOLI, WORK, FEB = (datetime.datetime(2027, 1, 2, 7, tzinfo=U), datetime.datetime(2027, 1, 5, 7, tzinfo=U), datetime.datetime(2027, 2, 2, 7, tzinfo=U))
DSESS = {'newActionAuthSessionV1': {'staffId': 'D-001', 'v': 1, 'at': 1}}

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- 1) bayram kuni (2-yanvar): direktor
        old = {'v': 1, 'cur': '2027-01', 'months': {'2026-12': {'rows': {'T-1': {'name': 'Sinov Bir', 'role': O, 'branch': '26-mikrorayon', 'parts': [0, 30, 7, 20, 15], 'base': 72, 'cert': 0, 'crit': [], 'ev': []}}}}}
        d = page(br, 'director', {**BASE, **DSESS, 'newActionStaffRatingPubV1': old}, HOLI)
        d.evaluate("()=>showDirectorView('rating')")
        pub = publish(d)
        de, ja = rows(pub, '2026-12'), rows(pub, '2027-01')
        ck('nashr: dekabr ballari aynan qo‘lda kiritilgani', {k: v.get('base') for k, v in de.items()} == EXP, {k: v.get('base') for k, v in de.items()})
        ck('nashr: dekabr mezonlari ham', de.get('T-1', {}).get('parts') == [19, 30, 6, 20, 13] and de.get('A-1', {}).get('parts') == [28, 30, 20, 15], de.get('T-1'))
        ck('nashr: kutilayotgan xodim belgisi bor', de.get('T-3', {}).get('wait') == 1 and not de.get('T-4', {}).get('wait'), de.get('T-3'))
        ck('nashr: yanvar 1–3 (bayram) hammada 100', ja and all(v.get('base') == 100 for v in ja.values()) and len(ja) == 6, {k: v.get('base') for k, v in ja.items()})
        ck('nashr: eski kod yozgan qatorga tegilmadi', pub['months']['2026-12'].get('rows', {}).get('T-1', {}).get('base') == 72, pub['months']['2026-12'].get('rows'))
        t = month(d, '2026-12')
        ck('direktor jadvali: dekabr', t.get('Sinov Bir') == '88' and t.get('Sinov Ikki') == '95' and t.get('Sinov Admin') == '93' and t.get('Sinov Supporter') == '96' and t.get('Sinov Tort') == '0', t)
        ck('direktor jadvali: kutilayotgani raqam emas, «kutilmoqda»', t.get('Sinov Uch') == 'kutilmoqda', t)
        ck('«Kuchli uchlik» davri haqiqiy oydan', 'Dekabrdan hozirgacha' in d.locator('#r-podium').inner_text(), d.locator('#r-podium').inner_text()[:200])
        ck('sarlavha yili to‘g‘ri (Dekabr 2026)', 'Dekabr 2026' in d.locator('#r-summary').inner_text(), d.locator('#r-summary').inner_text())
        if SHOT:
            d.locator('#view-rating').screenshot(path=SHOT + '/dir_dek.png')
        x = detail(d, 'Sinov Bir')
        ck('tafsilot: qo‘lda kiritilgani aytiladi, eski hisob va eski jarima yo‘q', 'qo‘lda kiritilgan' in x and 'Kechikkan' not in x and 'eski jarima' not in x and '19 / 20' in x and '88/100' in x.replace(' ', ''), x)
        x = detail(d, 'Sinov Ikki')
        ck('tafsilot: jami alohida berilgan (95, yig‘indi 92)', '95/100' in x.replace(' ', ''), x)
        ck('tafsilot: kutilayotgan xodim', 'kutilmoqda' in detail(d, 'Sinov Uch'))
        ck('tafsilot: supporter va adminda ham jarima/qayd oynasi yo‘q', all('Jarima' not in detail(d, n) for n in ('Sinov Supporter', 'Sinov Admin')))
        o = d.evaluate(OVR)
        ck('umumiy reyting: dekabr + yanvar', o.get('Sinov Bir') == ['88', '100', '188'] and o.get('Sinov Tort') == ['0', '100', '100'], o)
        ck('umumiy reyting: kutilayotgani belgilangan', o.get('Sinov Uch', [''])[0] == 'kutilmoqda' and o['Sinov Uch'][2] == '100', o.get('Sinov Uch'))
        t = month(d, '2027-01')
        ck('direktor jadvali: yanvar hammada 100', set(t.values()) == {'100'} and len(t) == 6, t)
        ck('sarlavha yili to‘g‘ri (Yanvar 2027)', 'Yanvar 2027' in d.locator('#r-summary').inner_text(), d.locator('#r-summary').inner_text())
        ck('tafsilot: onlayn hisob qachon boshlanishi aytiladi', '04.01.2027' in detail(d, 'Sinov Admin'), detail(d, 'Sinov Admin'))
        if SHOT:
            d.locator('#view-rating').screenshot(path=SHOT + '/dir_yan.png')
        # qotgan: davomat, jarima, guruh o'zgarsa ham dekabr o'zgarmaydi
        d.evaluate("""()=>{const a=JSON.parse(localStorage.newActionAttendanceV2);for(let i=2;i<20;i++)a.records['T-1|2026-12-'+String(i).padStart(2,'0')]={in1:'11:00',out1:'13:00'};localStorage.newActionAttendanceV2=JSON.stringify(a);
          const r=JSON.parse(localStorage.newActionDirectorRatingDemoV1);r.teacherDiscipline.push({id:'x2',key:'T-1',month:'2026-12',points:5,reason:'yana'});localStorage.newActionDirectorRatingDemoV1=JSON.stringify(r);
          window.dispatchEvent(new StorageEvent('storage',{key:'newActionAttendanceV2'}))}""")
        pub = publish(d)
        ck('dekabr qotgan', rows(pub, '2026-12').get('T-1', {}).get('base') == 88, rows(pub, '2026-12').get('T-1'))
        ck('davomat va jarima yozuvlari joyida', d.evaluate("()=>[Object.keys(JSON.parse(localStorage.newActionAttendanceV2).records).length,JSON.parse(localStorage.newActionDirectorRatingDemoV1).teacherDiscipline.length]") == [21, 2])
        # javob kelganda: kutilayotgan ball bazadan yangilansa ekran o'zi yangilanadi
        d.evaluate("""()=>{const k='newActionRatingManualV1',v=JSON.parse(localStorage[k]);v['2026-12'].rows['T-3']={p:[13,30,10,20,6],t:88};localStorage[k]=JSON.stringify(v);window.dispatchEvent(new StorageEvent('storage',{key:k}))}""")
        pub3 = publish(d)
        ck('kutilayotgan ball kiritilgach chiqadi', rows(pub3, '2026-12').get('T-3', {}).get('base') == 88 and not rows(pub3, '2026-12')['T-3'].get('wait'), rows(pub3, '2026-12').get('T-3'))
        # yanvarda (ish boshlanmasdan) yozilgan jarima darhol ayiriladi
        d.evaluate("""()=>{const k='newActionDirectorRatingDemoV1',r=JSON.parse(localStorage[k]);r.teacherDiscipline.push({id:'x3',key:'T-1',month:'2027-01',points:4,reason:'sinov'});localStorage[k]=JSON.stringify(r);window.dispatchEvent(new StorageEvent('storage',{key:k}))}""")
        x = rows(publish(d), '2027-01').get('T-1', {})
        ck('yanvar: jarima yozilsa 100 dan ayiriladi', x.get('base') == 96 and x.get('parts') == [20, 30, 6, 20, 20], (x, d.evaluate("()=>localStorage.newActionDirectorRatingDemoV1")))
        ck('direktor: JS xato yo‘q', not d.errs, d.errs)
        d.context.close()

        # ---------- menejer: faqat o'z filiali, boshqasi tegilmaydi
        m = page(br, 'manager', {**BASE, 'newActionAuthSessionV1': {'staffId': 'FM-026', 'v': 1, 'at': 1},
                                 'newActionStaffRatingPubV1': {'v': 1, 'cur': '2027-01', 'months': {'2026-12': {'r2': {'T-2': {'name': 'Sinov Ikki', 'branch': '21-mikrorayon', 'base': 95, 'role': O}}}}}}, HOLI)
        pm = publish(m)
        rm = rows(pm, '2026-12')
        ck('menejer: o‘z filiali dekabr ballari', rm.get('T-1', {}).get('base') == 88 and rm.get('A-1', {}).get('base') == 93 and rm.get('T-3', {}).get('wait') == 1, {k: v.get('base') for k, v in rm.items()})
        ck('menejer: boshqa filial qatori joyida', rm.get('T-2', {}).get('base') == 95, rm.get('T-2'))
        ck('menejer: JS xato yo‘q', not m.errs, m.errs)
        m.context.close()

        # ---------- o'qituvchi va supporter
        pub['months']['2026-12']['rows'] = {k: {**v, 'base': 11} for k, v in rows(pub, '2026-12').items()}  # eski panel yozgan eski hisob
        for panel, ph, pin, me in (('teacher', '90 706 24 25', '1113', 'Sinov Uch'), ('supporter', '90 706 24 24', '1114', 'Sinov Supporter')):
            p = page(br, panel, {**BASE, 'newActionStaffRatingPubV1': pub}, HOLI, mobile=True)
            login(p, ph, pin)
            staff_rank(p)
            p.select_option('select[data-nr=m]', '2027-01'); p.wait_for_timeout(200)
            c = p.evaluate(CARDS)
            ck(panel + ': yanvar hammada 100', len(c) == 6 and set(c.values()) == {'100'}, c)
            p.select_option('select[data-nr=m]', '2026-12'); p.wait_for_timeout(200)
            c = p.evaluate(CARDS)
            ck(panel + ': dekabr qo‘lda kiritilgani (eski hisob emas)', c.get('Sinov Bir') == '88' and c.get('Sinov Supporter') == '96', c)
            ck(panel + ': kutilayotgani «kutilmoqda»', c.get('Sinov Uch') == 'kutilmoqda', c)
            p.evaluate("i=>document.querySelector('[data-nrop=\"'+i+'\"]').click()", {v: k for k, v in NAME.items()}[me]); p.wait_for_timeout(200)
            x = p.locator('.nr-card.me').first.inner_text()
            ck(panel + ': o‘z kartasida izoh', ('kutilmoqda' if panel == 'teacher' else 'qo‘lda kiritilgan') in x, x)
            p.evaluate("()=>document.querySelector('[data-nrmode=all]').click()"); p.wait_for_timeout(200)
            x = p.locator('.nr-card', has_text='Sinov Uch').first.inner_text()
            ck(panel + ': umumiyda dekabr «kutilmoqda», jami 100', 'kutilmoqda' in x and '100' in x, x)
            if SHOT:
                p.screenshot(path=SHOT + '/' + panel + '.png', full_page=True)
            ck(panel + ': JS xato yo‘q', not p.errs, p.errs)
            p.context.close()

        # ---------- 2) ish boshlangan (5-yanvar, seshanba): onlayn
        s = copy.deepcopy(BASE)
        for i in ('T-1', 'T-2', 'T-3', 'T-4', 'A-1', 'S-1'):
            s['newActionAttendanceV2']['records'][i + '|2027-01-04'] = {'in1': '08:50', 'out1': '13:00', 'in2': '13:50', 'out2': '18:00'}
        s['newActionAttendanceV2']['records']['S-1|2027-01-04']['in1'] = '09:20'
        d = page(br, 'director', {**s, **DSESS}, WORK)
        d.evaluate("()=>showDirectorView('rating')")
        ja = rows(publish(d), '2027-01')
        ck('ish boshlangach: o‘qituvchi mezonlar bo‘yicha (30 faol → 15)', ja.get('T-1', {}).get('parts') == [20, 30, 10, 20, 15], ja.get('T-1'))
        ck('ish boshlangach: lidi yo‘q admin to‘liq 100', ja.get('A-1', {}).get('parts') == [30, 30, 20, 20], ja.get('A-1'))
        ck('ish boshlangach: supporter kechiksa −1, qayd yo‘q mezon hozircha to‘liq', ja.get('S-1', {}).get('parts') == [29, 30, 30, 10], ja.get('S-1'))
        d.evaluate("""()=>{const k='newActionDirectorLeadsDemoV1';localStorage[k]=JSON.stringify({leads:[1,2].map(i=>({id:i,name:'Lid '+i,phone:'+998 90 222 00 0'+i,status:i===1?'Sinov darsida':'Sinov darsidan keyin o‘chirildi',created:'2027-01-04',creator:'Sinov Admin',branch:'26-mikrorayon'}))});window.dispatchEvent(new StorageEvent('storage',{key:k}))}""")
        ja = rows(publish(d), '2027-01')
        ck('lid kiritilgach admin odatdagi foiz bo‘yicha (1/2 → 24, to‘lov 0/2 → 0)', ja.get('A-1', {}).get('parts') == [30, 24, 0, 20], ja.get('A-1'))
        ck('dekabr baribir qo‘lda kiritilgani', d.evaluate("()=>JSON.parse(localStorage.newActionStaffRatingPubV1).months['2026-12'].r2['A-1'].base") == 93)
        ck('5-yanvar: JS xato yo‘q', not d.errs, d.errs)
        d.context.close()

        # ---------- 3) yanvar tugagach (2-fevral): yetishmagani ayiriladi
        d = page(br, 'director', {**s, **DSESS}, FEB)
        pub = publish(d)
        ja, fe = rows(pub, '2027-01'), rows(pub, '2027-02')
        ck('oy tugagach: supporter kuzatuvi/o‘rniga darsi yo‘q → 0', ja.get('S-1', {}).get('parts', [])[1:] == [30, 0, 0], ja.get('S-1'))
        ck('oy tugagach: lidsiz admin → 0', ja.get('A-1', {}).get('parts', [])[1:] == [0, 0, 20], ja.get('A-1'))
        ck('fevral 1-ish kunidan keyin ham to‘liqdan boshlanadi', fe.get('A-1', {}).get('parts', [])[1:] == [30, 20, 20], fe.get('A-1'))
        st_ = d.evaluate("()=>['2027-01','2027-02','2027-05','2027-08'].map(m=>NARateM.start(m,['2027-01-01','2027-01-02','2027-01-03']))")
        ck('oyning birinchi ish kuni', st_ == ['2027-01-04', '2027-02-01', '2027-05-01', '2027-08-02'], st_)
        d.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
