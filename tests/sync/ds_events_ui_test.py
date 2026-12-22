"""Hodisalar alohida jadvalda (ds_pull/ds_put): panellar haqiqiy SQL funksiyalari (lokal Postgres) bilan birga.
Ishga tushirish: python3 tests/sync/ds_events_ui_test.py
 1) har panel avvalgidek ma'lumot ko'radi; 2) bitta davomat butun tarixni emas, faqat o'zgarganini yuboradi/oladi;
 3) ikki xodim bir vaqtda; 4) aloqa uzilib sahifa yopilsa ham o'zgarish yo'qolmaydi; 5) brauzer xotirasi to'lsa eski nusxa yangisini o'chirmaydi;
 6) server eski holatga qaytarilsa — eski yo'l; 7) tasodifiy almashuv oxirida hamma bir xil."""
import json, os, random, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from fake_cloud import open_panel
from pg_cloud import start, PgCloud, DS
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = int(os.environ.get('PORT_', 8815)); fails = []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:700], flush=True)
    if not c: fails.append(n)


def st(i, name, role, br, ph): return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'status': 'Faol', 'v': 1}


REG = {'history': [], 'list': [st('dddddddd', 'Dir', 'Direktor', 'Markaz', '+998907777777'), st('ffffffff', 'Mgr', 'Filial menejeri', '26-mikrorayon', '+998906666666'), st('99999999', 'Adm', 'Administrator', '21-mikrorayon', '+998908888888'),
                               st('aaaaaaaa', 'Ali Teacher', 'O‘qituvchi', '26-mikrorayon', '+998901111111'), st('bbbbbbbb', 'Vali Teacher', 'O‘qituvchi', '21-mikrorayon', '+998902222222'), st('cccccccc', 'Sup One', 'Supporter', '26-mikrorayon', '+998903333333')]}
F = time.strftime('%Y-%m-01')
grp = lambda n, b, t, i: {'days': ['mon', 'tue', 'wed', 'thu', 'fri', 'sat'], 'name': n, 'time': '10:30', 'room': '1', 'price': 480000, 'branch': b, 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': t, 'teacherId': i, 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}
at = lambda i: time.strftime('%Y-%m-') + '%02dT%02d:%02d:%02d.%03dZ' % (i % 20 + 1, i % 24, i % 60, i * 7 % 60, i * 13 % 1000)
SH = {'groups': [grp('G1', '26-mikrorayon', 'Ali Teacher', 'aaaaaaaa'), grp('G2', '21-mikrorayon', 'Vali Teacher', 'bbbbbbbb'), grp('G3', '26-mikrorayon', 'Vali Teacher', 'bbbbbbbb')],
      'people': [{'id': 'p%d' % i, 'name': 'Oquvchi %d' % i, 'phone': '+998 90 111 22 %02d' % i, 'pin': '12%02d' % i, 'directions': ['Ingliz tili']} for i in range(1, 10)],
      'enrollments': [{'id': 'e%d' % i, 'group': 'G%d' % ((i - 1) // 3 + 1), 'joined': F, 'activatedAt': F, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}} for i in range(1, 10)],
      'events': [{'id': 'v%d' % i, 'type': ['attendance', 'note', 'payment', 'group-module'][i % 4], 'at': at(i), 'date': at(i)[:10], 'group': 'G%d' % (i % 3 + 1), 'actor': 'Test', 'reason': 'Sinov yozuvi ' * 6} for i in range(900)], 'marketingShares': {}, 'migs': {}}
G = start('55468', {DS: SH, 'newActionStaffRegistryV1': REG, 'newActionDemoOffV1': 1, 'newActionFinanceMockV1': {'payments': [], 'expenses': [], 'debts': []}, 'newActionStudentAppV1': {'u': {}}, 'newActionKidsV1': {'daily': {}, 'grades': []}})
G['U']['adm'] = '99999999-9999-9999-9999-999999999999'; G['psql'](f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{G['U']['adm']}','admin','{G['B21']}','Adm','+998908888888')")
CL = PgCloud(G, REG, {'dddddddd': 'dir', 'ffffffff': 'mgr', '99999999': 'adm', 'aaaaaaaa': 'teacher', 'cccccccc': 'sup'})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
P = {'dir': ('director', 'dddddddd', 'super_admin', 'Markaz'), 'mgr': ('manager', 'ffffffff', 'manager', '26-mikrorayon'), 'adm': ('admin', '99999999', 'admin', '21-mikrorayon'), 'teacher': ('teacher', 'aaaaaaaa', 'teacher', '26-mikrorayon'), 'sup': ('supporter', 'cccccccc', 'supporter', '26-mikrorayon')}
LS = "k=>JSON.parse(localStorage.getItem(k)||'null')"
core = lambda d: {k: v for k, v in (d or {}).items() if k != 'events'}
byid = lambda d: {e['id']: e for e in (d or {}).get('events', [])}
# o'qituvchi panelida DirectorStore yo'q — u bo'limni to'g'ridan-to'g'ri localStorage orqali yozadi
EDIT = """([fn,a])=>{const S=window.DirectorStore,d=S?S.data:JSON.parse(localStorage.getItem('%s'));(new Function('d','a',fn))(d,a);S?S.save():localStorage.setItem('%s',JSON.stringify(d))}""" % (DS, DS)
legacy = lambda w: G['get'](w, DS)
def diff(a, b):
    ia, ib = byid(a), byid(b); return {'core': core(a) == core(b), 'fark': [k for k in core(b) if core(a).get(k) != core(b)[k]], 'ortiq': [i for i in ia if i not in ib][:5], 'yoq': [i for i in ib if i not in ia][:5], 'boshqa': [(ia[i], ib[i]) for i in ia if i in ib and ia[i] != ib[i]][:2]}
def same(p, w): a, b = p.evaluate(LS, DS), legacy(w); return (core(a) == core(b) and byid(a) == byid(b)), diff(a, b)


def pump(pages, ms):
    for _ in range(int(ms / 100)):
        for p in pages: p.wait_for_timeout(100 / len(pages))


def settle(pages, sec=25):
    """hamma saqlangan va hamma ko'rgan holat"""
    t = time.time(); r = {}
    while time.time() - t < sec:
        pump(list(pages.values()), 700)
        if all(p.evaluate("()=>NASync.status()") == 'saved' for p in pages.values()):
            r = {w: same(p, w) for w, p in pages.items()}
            if all(x[0] for x in r.values()): return True, ''
    return False, {w: x[1] for w, x in r.items() if not x[0]} or {w: p.evaluate("()=>NASync.status()") for w, p in pages.items()}


def ds_traffic(log): return [x for x in log if x[1] in ('ds_put', 'ds_pull') or DS in x[2]]


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        pg = {w: open_panel(br, CL, PORT, *t) for w, t in P.items()}
        r = settle(pg); ck('1. besh panel ochildi: har biri avvalgi (eski yo‘l) ma’lumotni ko‘radi', r[0], r[1])
        ck('1. o‘qituvchi faqat o‘z guruhi hodisalarini oladi', {e['group'] for e in pg['teacher'].evaluate(LS, DS)['events']} == {'G1'})
        ck('1. eski yo‘l bilan (butun bo‘lim) o‘qilmadi', not [x for x in CL.log if x[1] == 'select+data' and DS in x[2]], [x for x in CL.log if x[1] == 'select+data' and DS in x[2]][:3])
        # 2) bitta davomat
        CL.log.clear(); full = len(json.dumps(legacy('dir'), ensure_ascii=False))
        pg['mgr'].evaluate(EDIT, ["d.enrollments[0].marks[a[0]]='present';d.events.push({id:'dav1',type:'attendance',group:'G1',date:a[0],at:new Date().toISOString(),actor:'Mgr'})", [F]])
        r = settle(pg); ck('2. menejer davomati hamma panelga yetib bordi', r[0] and 'dav1' in byid(pg['teacher'].evaluate(LS, DS)) and 'dav1' in byid(pg['dir'].evaluate(LS, DS)), r[1])
        tr = ds_traffic(CL.log); ck(f"2. yuborildi/olindi: {[(x[1], x[3], x[4]) for x in tr]} (butun bo‘lim {full})", tr and all(x[3] + x[4] < full * .25 for x in tr) and not [x for x in tr if x[1] in ('state_put', 'select+data')], tr)
        CL.log.clear(); pg['dir'].evaluate(EDIT, ["d.events.push({id:'iz1',type:'note',group:'G1',at:new Date().toISOString(),note:'faqat hodisa'})", 0]); r = settle(pg)
        pt = [x for x in CL.log if x[1] == 'ds_put']; ck(f'2. faqat hodisa qo‘shilsa — o‘zak yuborilmaydi ({[x[3] for x in pt]} belgi)', r[0] and len(pt) == 1 and pt[0][3] < 600, (r[1], pt))
        # 3) bir vaqtda ikki xodim: bir xil guruh, turli o'quvchi; hodisa o'chirish + tahrirlash
        CL.log.clear()
        for w, a in (('mgr', ['e2', 'q1']), ('teacher', ['e1', 'q2']), ('dir', ['e3', 'q3'])):
            pg[w].evaluate(EDIT, ["d.enrollments.find(e=>e.id===a[0][0]).marks[a[1]]='absent';d.events.push({id:a[0][1],type:'attendance',group:'G1',at:new Date().toISOString()})", [a, F]])
        pg['adm'].evaluate(EDIT, ["d.events.find(e=>e.id==='v1').reason='admin tuzatdi';d.events=d.events.filter(e=>e.id!=='v4')", 0])
        r = settle(pg, 40); D = legacy('dir'); ev = byid(D)
        ck('3. to‘rt xodim bir vaqtda saqladi — hech narsa yo‘qolmadi', r[0] and {'q1', 'q2', 'q3'} <= set(ev) and [e['marks'].get(F) for e in D['enrollments'][:3]] == ['absent'] * 3 and ev['v1']['reason'] == 'admin tuzatdi' and 'v4' not in ev, (r[1], [e['marks'] for e in D['enrollments'][:3]]))
        ck('3. konflikt haqiqatan bo‘ldi', any(x[5] == '40001' for x in CL.log), [x[1:] for x in CL.log if x[1] == 'ds_put'])
        # o'qituvchi: mavzuni almashtirish (eskisini o'chirib yangisini yozadi) va begona guruhga hodisa yozish
        pg['teacher'].evaluate(EDIT, ["d.events=d.events.filter(e=>e.id!=='v3');d.events.push({id:'mod1',type:'group-module',group:'G1',topic:'3 a/b',at:new Date().toISOString()},{id:'beg1',type:'note',group:'G2',at:new Date().toISOString()})", 0])
        r = settle(pg); ev = byid(legacy('dir')); ck('3. o‘qituvchi: o‘ziniki yozildi, begona guruh hodisasi qabul qilinmadi va panelidan ham olib tashlandi', r[0] and 'mod1' in ev and 'v3' not in ev and 'beg1' not in ev, r[1])
        # 4) aloqa yo'q + sahifa qayta ochildi
        CL.fail = lambda w, n, a: {'message': 'TypeError: Failed to fetch'} if w['sid'] == 'ffffffff' and n in ('ds_put', 'state_put') else None
        pg['mgr'].evaluate(EDIT, ["d.enrollments[1].marks[a[0]]='late';d.people[0].name='Yangi ism';d.events.push({id:'off1',type:'person-edit',group:'G1',at:new Date().toISOString()});d.events.find(e=>e.id==='v6').reason='oflayn tuzatish';d.events=d.events.filter(e=>e.id!=='v9')", [F]])
        pg['dir'].evaluate(EDIT, ["d.enrollments[2].marks[a[0]]='late';d.people[1].name='Direktor o‘zgartirdi';d.events.push({id:'on1',type:'note',group:'G3',at:new Date().toISOString()});d.events=d.events.filter(e=>e.id!=='v12')", [F]])
        pump(list(pg.values()), 6000)
        bs = pg['mgr'].evaluate("()=>[localStorage.getItem('newActionSyncBaseDsV1')||'',localStorage.getItem('newActionSyncBaseV1')||'',localStorage.getItem('%s').length]" % DS)
        ck(f'4. oflaynda tayanch nusxa hodisalarni takrorlamaydi ({len(bs[0])} belgi, bo‘lim {bs[2]})', 0 < len(bs[0]) < bs[2] * .3 and DS not in bs[1], (len(bs[0]), len(bs[1])))
        pg['mgr'].on('dialog', lambda d: d.accept()); pg['mgr'].reload(); pg['mgr'].wait_for_timeout(3000); CL.fail = None
        pg['mgr'].wait_for_function("()=>window.NASync&&['saved','saving','retry'].includes(NASync.status())", timeout=20000); pg['mgr'].evaluate("()=>NASync.flush()")
        r = settle(pg, 40); D = legacy('dir'); ev = byid(D); nm = {p['id']: p['name'] for p in D['people']}
        ck('4. sahifa qayta ochilgach oflayn o‘zgarishlar yuborildi, direktorniki ham qoldi', r[0] and nm['p1'] == 'Yangi ism' and nm['p2'] == 'Direktor o‘zgartirdi' and D['enrollments'][1]['marks'].get(F) == 'late' and D['enrollments'][2]['marks'].get(F) == 'late' and {'off1', 'on1'} <= set(ev) and ev['v6']['reason'] == 'oflayn tuzatish' and 'v9' not in ev and 'v12' not in ev, (r[1], nm['p1'], nm['p2'], [x for x in ('off1', 'on1', 'v9', 'v12') if x in ev]))
        ck('4. tayanch nusxa tozalandi', pg['mgr'].evaluate("()=>localStorage.getItem('newActionSyncBaseDsV1')") is None)
        # tayanch nusxasi yo'q (yozib ulgurmagan) holat: versiya o'zgarmagan bo'lsa mahalliy tuzatish baribir yuboriladi
        CL.fail = lambda w, n, a: {'message': 'TypeError: Failed to fetch'} if w['sid'] == 'ffffffff' and n in ('ds_put', 'state_put') else None
        pg['mgr'].evaluate(EDIT, ["d.people[6].name='Tayanchsiz';d.events.find(e=>e.id==='v15').reason='tayanchsiz tuzatish';d.events.push({id:'tb1',type:'note',group:'G1',at:new Date().toISOString()})", 0]); pg['mgr'].wait_for_timeout(1500)
        pg['mgr'].evaluate("()=>localStorage.removeItem('newActionSyncBaseDsV1')"); pg['mgr'].evaluate("()=>{const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k!=='newActionSyncBaseDsV1')s.call(this,k,v)}}"); pg['mgr'].reload(); CL.fail = None
        pg['mgr'].wait_for_function("()=>window.NASync&&['saved','saving','retry'].includes(NASync.status())", timeout=20000); r = settle(pg, 40); D = legacy('dir'); ev = byid(D)
        ck('4. tayanch nusxasiz ham saqlanmagan tuzatish yo‘qolmadi', r[0] and {p['id']: p['name'] for p in D['people']}['p7'] == 'Tayanchsiz' and ev['v15']['reason'] == 'tayanchsiz tuzatish' and 'tb1' in ev, (r[1], ev['v15'].get('reason'), 'tb1' in ev))
        # 5) brauzer xotirasi to'la: yangi nusxa yozilmasa, eski nusxa bazadagini o'chirmasligi kerak
        pg['adm'].context.add_init_script("(()=>{if(!localStorage.getItem('__full'))return;const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(localStorage.getItem('__full')&&k==='%s'&&this===localStorage)throw new DOMException(\"Failed to execute 'setItem' on 'Storage': Setting the value of '\"+k+\"' exceeded the quota.\",'QuotaExceededError');return s.call(this,k,v)}})()" % DS)
        pg['adm'].evaluate("()=>localStorage.setItem('__full','1')"); pg['adm'].goto(f'http://127.0.0.1:{PORT}/vercel.json')
        pg['dir'].evaluate(EDIT, ["d.events.push({id:'tola1',type:'note',group:'G2',at:new Date().toISOString()});d.people[3].name='To‘la paytida'", 0]); settle({'dir': pg['dir']})
        pg['adm'].goto(f'http://127.0.0.1:{PORT}/admin.html'); pg['adm'].wait_for_timeout(4000); st0 = pg['adm'].evaluate("()=>[NASync.status(),JSON.parse(localStorage.getItem('newActionSyncVerV2')||'{}')['%s']]" % DS)
        pg['adm'].evaluate("()=>localStorage.removeItem('__full')")
        pg['adm'].evaluate(EDIT, ["d.events.push({id:'keyin1',type:'note',group:'G2',at:new Date().toISOString()})", 0])
        r = settle(pg, 40); D = legacy('dir'); ev = byid(D); ck('5. xotira to‘la bo‘lgan panel keyin saqlaganda boshqalarning o‘zgarishini o‘chirmadi', r[0] and {'tola1', 'keyin1'} <= set(ev) and D['people'][3]['name'] == 'To‘la paytida', (r[1], st0, D['people'][3]['name']))
        # 7) tasodifiy almashuv
        rnd = random.Random(int(os.environ.get('SEED', '3'))); made, gone = set(), set()
        OPS = [("d.events.push({id:a.id,type:'attendance',group:a.g,at:a.at})", 1), ("const v=d.events.filter(e=>e.group===a.g&&!a.keep.includes(e.id));if(v.length){const x=v[a.n%v.length];x.reason='t'+a.id}", 0),
               ("const e=d.enrollments.filter(e=>e.group===a.g)[a.n%3];if(e)e.marks[a.d]=['present','absent','late'][a.n%3]", 0), ("const g=d.groups.find(g=>g.name===a.g);if(g){g.module=String(a.n);d.events.push({id:a.id,type:'group-module',group:a.g,at:a.at})}", 1)]
        for i in range(int(os.environ.get('STEPS', '36'))):
            w = rnd.choice(['dir', 'mgr', 'adm', 'teacher']); g = {'dir': rnd.choice(['G1', 'G2', 'G3']), 'mgr': rnd.choice(['G1', 'G3']), 'adm': 'G2', 'teacher': 'G1'}[w]; o, mk = rnd.choice(OPS); a = {'id': f'r{i}', 'g': g, 'n': rnd.randint(0, 999), 'd': F[:8] + '%02d' % rnd.randint(1, 28), 'at': at(rnd.randint(0, 5000)), 'keep': []}
            pg[w].evaluate(EDIT, [o, a]); made |= {a['id']} if mk else set()
            if rnd.random() < .15: pg[w].evaluate("()=>NASync.flush()"); pg[w].reload(); pg[w].wait_for_function("()=>window.NASync&&['saved','saving','retry'].includes(NASync.status())", timeout=20000)
            pump(list(pg.values()), rnd.choice([0, 100, 400, 1500]))
        r = settle(pg, 60); ev = byid(legacy('dir')); ck(f'7. {len(made)} ta yangi hodisa, tasodifiy tartibda, qayta ochishlar bilan: hammasi bazada va hamma panel bir xil', r[0] and made <= set(ev), (r[1], sorted(made - set(ev))))
        # 6) server qaytarilsa (funksiyalar yo'q) — eski yo'l
        CL.noDs = True; G['psql'](f=G['BACKF']); CL.log.clear()
        pg['mgr'].evaluate(EDIT, ["d.events.push({id:'eski1',type:'note',group:'G1',at:new Date().toISOString()})", 0]); r = settle(pg, 40)
        ck('6. server eski holatga qaytarilsa ham saqlash va yangilanish ishlaydi', r[0] and 'eski1' in byid(legacy('dir')) and any(x[1] == 'state_put' and x[2] == DS for x in CL.log), (r[1], [x[1:4] for x in CL.log if x[1] != 'select'][:8]))
        ck('konsolda JS xato yo‘q', not [e for p in pg.values() for e in p.errs], [e for p in pg.values() for e in p.errs][:4])
    finally:
        br.close(); srv.terminate()
print('JAMI: ' + ('hammasi OK' if not fails else f'{len(fails)} ta xato: {fails}')); sys.exit(1 if fails else 0)
