"""Panel qayta ochilganda bulutdagi yangilik sahifani ikkinchi marta yuklamasdan chiqadi (soxta bulut).
Ishga tushirish: python3 tests/sync/live_open_test.py
 1) profil, ruxsatlar va versiyalar bir vaqtda so'raladi (birin-ketin emas);
 2) boshqa xodim o'quvchi/lid/to'lov/davomat qo'shgan bo'lsa: sahifa BIR marta yuklanadi va yangilik ko'rinadi;
 3) shundan keyin saqlangan o'zgarish boshqa xodimnikini o'chirmaydi;
 4) xotirada ushlanadigan bo'lim (xodimlar, sozlamalar) o'zgarsa — avvalgidek bir marta qayta yuklanadi;
 5) bo'sh brauzerda birinchi ochilish ham avvalgidek ishlaydi;
 6) boshqa xodimdan kelgan to'lov/lid/davomat o'chirilsa — o'chadi, qaytib kelmaydi (ochilishda kelgani ham, ochiq turganda kelgani ham);
 7) panel ochiq turganda kelgan yangilik: Moliya bo'limi joyida qoladi, yozilayotgan matn va ochiq oyna buzilmaydi, lidlar doskasi yangilanadi."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from fake_cloud import Cloud, open_panel, jsonb, DS
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = int(os.environ.get('PORT_', 8836))
ALL = ['director', 'manager', 'admin', 'teacher', 'supporter']
if not os.environ.get('PANEL'):  # panellar mustaqil — parallel (LANES ta birdan, standart 3); PANEL=admin — faqat bittasi
    q, live, bad = list(enumerate(ALL)), [], 0
    while q or live:
        while q and len(live) < int(os.environ.get('LANES', 3)):
            i, n = q.pop(0); live.append(subprocess.Popen(sys.orig_argv, env={**os.environ, 'PANEL': n, 'PORT_': str(PORT + i)}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        c = live.pop(0); print(c.communicate()[0], end='', flush=True); bad |= bool(c.returncode)
    sys.exit(1 if bad else 0)
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
LEADS, FIN, ATT, SET, REGK = 'newActionDirectorLeadsDemoV1', 'newActionFinanceMockV1', 'newActionAttendanceV2', 'newActionDirectorSettingsDemoV1', 'newActionStaffRegistryV1'


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:500], flush=True)
    if not c: fails.append(n)


def st(i, name, role, br, ph):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': '+998 90 000 00 ' + ph, 'branch': br, 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}


F, TD = time.strftime('%Y-%m-01'), time.strftime('%Y-%m-%d')
REG = {'history': [], 'list': [st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '01'), st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '02'), st('A-026', 'Test Admin', 'Administrator', '26-mikrorayon', '03'),
                               st('T-1', 'Ustoz Bir', 'O‘qituvchi', '26-mikrorayon', '04'), st('S-1', 'Supporter Bir', 'Supporter', '26-mikrorayon', '05')]}
G = {'days': ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'], 'name': 'A 1', 'time': '10:30', 'room': '1', 'price': 480000, 'branch': '26-mikrorayon', 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': 'Ustoz Bir',
     'teacherId': 'T-1', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}
person = lambda i: {'id': 'p%d' % i, 'name': 'Oquvchi %d' % i, 'phone': '+998 90 111 22 %02d' % i, 'directions': ['Ingliz tili']}
enr = lambda i: {'id': 'e%d' % i, 'group': 'A 1', 'joined': F, 'activatedAt': F, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}}
lead = lambda i: {'id': 9000 + i, 'name': 'Lid %d' % i, 'phone': '+998 90 222 33 %02d' % i, 'phone2': '', 'source': 'Instagram', 'stage': 0, 'group': 'new', 'status': 'Lidda', 'teacher': '', 'branch': '26-mikrorayon', 'creator': 'Test Admin', 'created': TD, 'history': []}
pay = lambda i, s: {'id': 'pay%d' % i, 'personId': 'p%d' % i, 'student': 'Oquvchi %d' % i, 'group': 'A 1', 'date': TD, 'amount': s, 'method': 'Naqd', 'purpose': 'Kurs to‘lovi', 'kind': 'course', 'createdAt': TD + 'T10:00:00.000Z', 'branch': '26-mikrorayon'}
DB = lambda: json.loads(json.dumps({DS: {'groups': [G], 'people': [person(1), person(2)], 'enrollments': [enr(1), enr(2)], 'events': [], 'marketingShares': {}}, REGK: REG, 'newActionDemoOffV1': 1,
                                    FIN: {'payments': [pay(1, 200000)], 'expenses': [], 'debts': []}, LEADS: {'leads': [lead(1)], 'locks': {'new': True}, 'deleted': []}, SET: {'holidays': []}}))
PANELS = [('director', 'D-001', 'super_admin', 'Markaz', {}), ('manager', 'FM-026', 'manager', '26-mikrorayon', {}), ('admin', 'A-026', 'admin', '26-mikrorayon', {}),
          ('teacher', 'T-1', 'teacher', '26-mikrorayon', {'naTeacherSession': 'T-1'}), ('supporter', 'S-1', 'supporter', '26-mikrorayon', {'naSupporterSession': 'S-1'})]
PANELS = [x for x in PANELS if x[0] == os.environ['PANEL']]
UP = "()=>window.NASync&&['saved','saving'].includes(NASync.status())"


def other(cl, k, f):
    """Boshqa xodim bulutda o'zgartirdi."""
    d = json.loads(json.dumps(cl.db[k]['data'])); f(d)
    cl.db[k] = {'data': jsonb(d), 'version': cl.db[k]['version'] + 1}


def reopen(pg):
    """Panelni qayta ochadi; sahifa necha marta yuklanganini qaytaradi."""
    n = []
    f = lambda r: n.append(1) if r.is_navigation_request() and r.frame == pg.main_frame else None
    pg.on('request', f)
    pg.reload(); pg.wait_for_timeout(1500); pg.wait_for_function(UP, timeout=20000); pg.wait_for_timeout(500)
    pg.remove_listener('request', f)
    return len(n)


DEL = "([k,p,id])=>{const d=JSON.parse(localStorage.getItem(k));d[p]=d[p].filter(x=>String(x.id)!==String(id));localStorage.setItem(k,JSON.stringify(d))}"
LS = "k=>JSON.parse(localStorage.getItem(k)||'null')"
with sync_playwright() as pw:
    br = pw.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    try:
        for panel, sid, role, branch, ss in PANELS:
            cl = Cloud(DB()); office = panel in ('director', 'manager', 'admin')
            pg = open_panel(br, cl, PORT, panel, sid, role, branch)
            if ss:
                pg.evaluate("s=>{for(const k in s)sessionStorage.setItem(k,s[k])}", ss)
            pg.wait_for_timeout(500)
            ck(f'{panel}: bo‘sh brauzer bulutdan to‘ldi', len(pg.evaluate(LS, DS)['people']) == 2)
            reopen(pg)
            ck(f'{panel}: yangilik bo‘lmasa sahifa bir marta yuklanadi', reopen(pg) == 1)
            # 1) bir vaqtda so'rash
            slow = cl.route(pg.who)
            pg.unroute('**/__cloud')
            pg.add_init_script("(()=>{const f=window.fetch;window.__rq=[];window.fetch=(u,o)=>{if(!/__cloud/.test(u))return f(u,o);const q=JSON.parse(o.body);__rq.push({n:q.name||q.table+':'+q.cols.slice(0,11),t:performance.now()});return new Promise(r=>setTimeout(r,250)).then(()=>f(u,o))}})()")
            pg.route('**/__cloud', slow)
            pg.reload(); pg.wait_for_function(UP, timeout=20000)
            rq = pg.evaluate("()=>__rq"); t = {}
            for r in rq: t.setdefault(r['n'], r['t'])
            tt = [t.get('state_acl'), t.get('app_state:key,version'), next((v for k, v in t.items() if k.startswith('profiles')), None)]
            ck(f'{panel}: profil, ruxsat va versiyalar bir vaqtda so‘raladi', None not in tt and max(tt) - min(tt) < 120, rq[:6])
            # 2) boshqa xodimning o'zgarishlari
            other(cl, DS, lambda d: (d['people'].append(person(3)), d['enrollments'].append(enr(3)), d['enrollments'][0]['marks'].update({TD: 'present'})))
            other(cl, LEADS, lambda d: (d['leads'].insert(0, lead(2)), d.update(sources=['Yangi manba'])))
            other(cl, FIN, lambda d: d['payments'].insert(0, pay(2, 345000)))
            n = reopen(pg)
            ck(f'{panel}: yangilik bo‘lsa ham sahifa bir marta yuklanadi', n == 1, n)
            ck(f'{panel}: yangiliklar brauzerga tushdi', len(pg.evaluate(LS, DS)['people']) == 3 and len(pg.evaluate(LS, LEADS)['leads']) == 2 and len(pg.evaluate(LS, FIN)['payments']) == 2)
            if office:
                ck(f'{panel}: yangi o‘quvchi panel xotirasida', pg.evaluate("()=>DirectorStore.data.people.length===3&&DirectorStore.data.enrollments[0].marks['%s']==='present'" % TD))
                ck(f'{panel}: yangi lid doskada', pg.evaluate("()=>{const s=document.querySelector('#lead-branch');return /Lid 2/.test((document.querySelector('.lead-board')||document.querySelector('#view-leads')||document.body).textContent)}"))
                # 3) shundan keyin saqlash boshqa xodimnikini o'chirmaydi
                pg.evaluate("()=>{const p=DirectorStore.data.people.find(x=>x.id==='p1');p.name='Oquvchi Bir';DirectorStore.save()}")
                pg.wait_for_timeout(4500)
                ds = cl.db[DS]['data']
                ck(f'{panel}: saqlash boshqa xodim qo‘shgan o‘quvchini o‘chirmaydi', len(ds['people']) == 3 and ds['people'][0]['name'] == 'Oquvchi Bir' and ds['enrollments'][0]['marks'].get(TD) == 'present', ds['people'])
                other(cl, LEADS, lambda d: d['leads'].insert(0, lead(3)))
                ck(f'{panel}: yana yangi lid — bir marta yuklanadi', reopen(pg) == 1)
                sel = pg.evaluate("()=>{const b=document.querySelector('[data-lock],.lead-lock,[data-lead-lock]');if(!b)return null;b.click();return b.outerHTML.slice(0,120)}")
                pg.wait_for_timeout(4500)
                ld = cl.db[LEADS]['data']
                ck(f'{panel}: lidlar bo‘limida saqlash yangi lidlarni o‘chirmaydi', len(ld['leads']) == 3 and ld.get('sources') == ['Yangi manba'], (sel, [x['name'] for x in ld['leads']], ld.get('sources')))
            else:
                txt = pg.evaluate("()=>document.querySelector('#app-root').hidden?'':document.querySelector('#app-root').innerText")
                ck(f'{panel}: panel ochiq va ishlayapti', len(txt) > 50, txt)
            # 4) xotirada ushlanadigan bo'lim
            other(cl, REGK, lambda d: d['list'].append(st('T-9', 'Ustoz Yangi', 'O‘qituvchi', '26-mikrorayon', '09')))
            n = reopen(pg)
            ck(f'{panel}: xodimlar ro‘yxati o‘zgarsa ' + ('qayta yuklanadi' if office else 'ham bir marta yuklanadi'), n == (2 if office else 1) and any(x['id'] == 'T-9' for x in pg.evaluate(LS, REGK)['list']), n)
            ck(f'{panel}: JS xato yo‘q', not pg.errs, pg.errs[:3])
            pg.context.close()
        # 6) boshqa xodimdan kelgan yozuvni o'chirish
        for panel, sid, role, branch, ss in PANELS:
            for way in ('ochilishda', 'ochiq turganda'):
                cl = Cloud(DB()); pg = open_panel(br, cl, PORT, panel, sid, role, branch)
                if ss: pg.evaluate("s=>{for(const k in s)sessionStorage.setItem(k,s[k])}", ss)
                reopen(pg); reopen(pg)
                other(cl, FIN, lambda d: d['payments'].insert(0, pay(2, 345000))); other(cl, LEADS, lambda d: d['leads'].insert(0, lead(2)))
                other(cl, DS, lambda d: d['enrollments'][0]['marks'].update({TD: 'present'}))
                if way == 'ochilishda': reopen(pg)
                else: pg.wait_for_timeout(3500)
                got = len(pg.evaluate(LS, FIN)['payments']) == 2 and len(pg.evaluate(LS, LEADS)['leads']) == 2
                pg.evaluate(DEL, [FIN, 'payments', 'pay2']); pg.evaluate(DEL, [LEADS, 'leads', '9002'])
                if panel in ('director', 'manager', 'admin'): pg.evaluate("d=>{delete DirectorStore.data.enrollments[0].marks[d];DirectorStore.save()}", TD)
                else: pg.evaluate("([k,d])=>{const x=JSON.parse(localStorage.getItem(k));delete x.enrollments[0].marks[d];localStorage.setItem(k,JSON.stringify(x))}", [DS, TD])
                pg.wait_for_timeout(3500)
                r = [[x['id'] for x in cl.db[FIN]['data']['payments']], [x['id'] for x in cl.db[LEADS]['data']['leads']], TD in cl.db[DS]['data']['enrollments'][0]['marks']]
                ck(f'{panel}, {way} kelgan to‘lov, lid, davomat o‘chirilsa qaytib kelmaydi', got and r == [['pay1'], [9001], False], (got, r))
                pg.context.close()
        # 7) panel ochiq turganda
        for panel, sid, role, branch, ss in [x for x in PANELS if not x[4]]:
            cl = Cloud(DB()); pg = open_panel(br, cl, PORT, panel, sid, role, branch); reopen(pg)
            tabs = pg.evaluate("()=>{(window.showDirectorView||(()=>{}))('finance');return [...document.querySelectorAll('#view-finance [data-fin-tab]')].map(b=>b.dataset.finTab)}"); bad = []
            for i, tb in enumerate(tabs):
                see = "()=>{const v=document.querySelector('#view-finance'),s=v.querySelector('[data-fin-tab].selected');return[s&&s.dataset.finTab,v.innerText.length>200,v.querySelectorAll('input,select').length]}"
                pg.evaluate("t=>document.querySelector(`#view-finance [data-fin-tab=\"${t}\"]`).click()", tb); pg.wait_for_timeout(300); a = pg.evaluate(see)
                other(cl, FIN, lambda d: d['payments'].insert(0, pay(2, 1000 * (i + 5)) | {'id': f'n{i}'})); pg.wait_for_timeout(2600); b = pg.evaluate(see)
                if a != b or len(pg.evaluate(LS, FIN)['payments']) != i + 2: bad.append((tb, a, b))
            ck(f'{panel}: Moliya ochiq turganda yangilik kelsa {len(tabs)} ta ichki bo‘lim joyida qoladi', len(tabs) > 2 and not bad, bad)
            pg.evaluate("()=>showDirectorView('leads')"); pg.wait_for_timeout(300)
            q = "()=>[...document.querySelectorAll('.lead-person')].map(x=>x.dataset.leadId).join()"
            other(cl, LEADS, lambda d: d['leads'].insert(0, lead(4))); pg.wait_for_timeout(2600)
            ck(f'{panel}: boshqa xodim qo‘shgan lid doskaga o‘zi chiqadi', '9004' in pg.evaluate(q), pg.evaluate(q))
            pg.focus('#lead-name-search'); pg.keyboard.type('Lid'); el = pg.evaluate("()=>{window.__b=document.querySelector('.lead-person');return !!__b}")
            other(cl, LEADS, lambda d: d['leads'].insert(0, lead(5))); pg.wait_for_timeout(2600)
            ck(f'{panel}: qidiruv yozilayotganda doska qayta chizilmaydi, matn joyida', el and pg.evaluate("()=>document.querySelector('#lead-name-search').value==='Lid'&&document.activeElement.id==='lead-name-search'&&__b.isConnected"))
            pg.evaluate("()=>{const i=document.querySelector('#lead-name-search');i.value='';i.dispatchEvent(new Event('input',{bubbles:true}));i.blur()}"); pg.wait_for_timeout(2600)
            ck(f'{panel}: yozib bo‘lgach yangilik chiqadi', '9005' in pg.evaluate(q), pg.evaluate(q))
            pg.evaluate("()=>{const d=document.createElement('dialog');d.id='tst';document.body.append(d);d.showModal()}")
            other(cl, LEADS, lambda d: d['leads'].insert(0, lead(6))); pg.wait_for_timeout(2600); a = '9006' in pg.evaluate(q)
            pg.evaluate("()=>document.querySelector('#tst').close()"); pg.wait_for_timeout(2600)
            ck(f'{panel}: ochiq oyna yopilguncha kutadi, so‘ng chiqadi', not a and '9006' in pg.evaluate(q), (a, pg.evaluate(q)))
            ck(f'{panel}: 7-qismda JS xato yo‘q', not pg.errs, pg.errs[:3]); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('\nXATOLAR: %d' % len(fails)); sys.exit(1 if fails else 0)
