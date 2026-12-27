"""Direktor bosh sahifasidagi grafiklar («O‘quvchilar soni», «Oylik tushum») ma'lumot o'zgarganda o'zi yangilanadi (soxta bulut).
Ishga tushirish: python3 tests/sync/home_chart_test.py
 1) panel ochilayotganda kelgan yangilik (sahifa qayta yuklanmaydi); 2) panel ochiq turganda boshqa xodim qo'shgan o'quvchi va to'lov;
 3) faqat to'lov (Moliya) yoki faqat o'quvchi o'zgarganda ham; 4) direktorning o'zi to'lov/o'quvchi qo'shganda va o'chirganda;
 5) tanlangan oldingi oy saqlanadi; 6) o'zgarish bo'lmasa grafik qayta chizilmaydi (ochiq izoh yopilib ketmaydi).
Har safar grafik qiymati sahifa qayta ochilgandagi bilan va filial kartasidagi raqam bilan solishtiriladi."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from fake_cloud import Cloud, open_panel, jsonb, DS
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = int(os.environ.get('PORT_', 8874))
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIN, REGK = 'newActionFinanceMockV1', 'newActionStaffRegistryV1'
F, TD = time.strftime('%Y-%m-01'), time.strftime('%Y-%m-%d')
y, m = int(F[:4]), int(F[5:7]) - 1
PM = '%d-%02d' % ((y, m) if m else (y - 1, 12))


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:600], flush=True)
    if not c: fails.append(n)


grp = lambda n, br: {'days': ['mon', 'wed', 'fri'], 'name': n, 'time': '10:30', 'room': '1', 'price': 480000, 'branch': br, 'course': 'Elementary', 'status': 'Faol', 'endDate': '2099-10-06', 'teacher': '', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': PM + '-01'}
person = lambda i: {'id': 'p%d' % i, 'name': 'Oquvchi %d' % i, 'phone': '+998 90 111 22 %02d' % i, 'directions': ['Ingliz tili']}
enr = lambda i, g='A 1', d=PM + '-05': {'id': 'e%d' % i, 'group': g, 'joined': d, 'activatedAt': d, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}}
pay = lambda i, s, g='A 1', d=TD: {'id': 'pay%d' % i, 'personId': 'p%d' % i, 'student': 'Oquvchi %d' % i, 'group': g, 'date': d, 'amount': s, 'method': 'Naqd', 'purpose': 'Kurs to‘lovi', 'kind': 'course', 'createdAt': d + 'T10:00'}
DB = lambda: json.loads(json.dumps({DS: {'groups': [grp('A 1', '26-mikrorayon'), grp('B 1', '21-mikrorayon')], 'people': [person(1), person(2)], 'enrollments': [enr(1), enr(2, 'B 1')], 'events': [], 'marketingShares': {}},
                                    REGK: {'history': [], 'list': [{'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'position': 'Direktor', 'phone': '+998 90 000 00 01', 'branch': 'Markaz', 'status': 'Faol', 'v': 1}]}, 'newActionDemoOffV1': 1,
                                    FIN: {'payments': [pay(1, 200000), pay(2, 300000, 'B 1', PM + '-10')], 'expenses': [], 'debts': []}, 'newActionDirectorSettingsDemoV1': {'holidays': []}}))
UP = "()=>window.NASync&&['saved','saving'].includes(NASync.status())"
# har grafik: {filial rangi tartibida oxirgi nuqtalar}; kartalar: o'quvchi soni va tushum
SEE = """()=>{const o={};document.querySelectorAll('.compare-panel').forEach(p=>{o[p.dataset.compare]=[...p.querySelectorAll('.chart-point')].map(c=>c.getAttribute('aria-label').replace(/^(\\S+) \\d+, /,'$1|'))});
 o.lines=[...document.querySelectorAll('.compare-panel polyline')].map(l=>l.getAttribute('points'));o.cards=[...document.querySelectorAll('#director-home .branch')].map(c=>{const v=c.querySelectorAll('.metric strong');return[v[0].textContent,v[3].textContent]});return o}"""


def last(s, k, br): return [x.split(', ')[-1] if k == 'students' else x.split(br + ', ')[-1] for x in s[k] if br in x][-1]


def other(cl, k, f):
    d = json.loads(json.dumps(cl.db[k]['data'])); f(d); cl.db[k] = {'data': jsonb(d), 'version': cl.db[k]['version'] + 1}


def reopen(pg): pg.reload(); pg.wait_for_timeout(1500); pg.wait_for_function(UP, timeout=20000); pg.wait_for_timeout(700)


def same(pg, name, st26, rev26):
    """Grafik kutilgan qiymatda, kartaga mos va qayta ochilgandagi bilan bir xil."""
    a = pg.evaluate(SEE); reopen(pg); reopen(pg); b = pg.evaluate(SEE)
    ck(name, last(a, 'students', '26-mikrorayon') == st26 and last(a, 'revenue', '26-mikrorayon') == rev26 and a['cards'][0][0] == st26.split()[0] and a == b, (last(a, 'students', '26-mikrorayon'), last(a, 'revenue', '26-mikrorayon'), a['cards'], 'qayta ochilgach', b['cards'], a == b))


with sync_playwright() as pw:
    br = pw.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    try:
        cl = Cloud(DB()); pg = open_panel(br, cl, PORT, 'director', 'D-001', 'super_admin', 'Markaz'); reopen(pg); reopen(pg)
        a = pg.evaluate(SEE); ck('boshlang‘ich qiymatlar to‘g‘ri', last(a, 'students', '26-mikrorayon') == '1 nafar' and last(a, 'revenue', '26-mikrorayon') == '200,000 so‘m' and len(a['lines']) == 4, a)
        # 1) ochilishda
        other(cl, FIN, lambda d: d['payments'].insert(0, pay(3, 100000))); other(cl, DS, lambda d: (d['people'].append(person(3)), d['enrollments'].append(enr(3))))
        reopen(pg); same(pg, 'ochilayotganda kelgan o‘quvchi va to‘lov grafikda', '2 nafar', '300,000 so‘m')
        # 2) ochiq turganda, ikkalasi
        other(cl, FIN, lambda d: d['payments'].insert(0, pay(4, 50000))); other(cl, DS, lambda d: (d['people'].append(person(4)), d['enrollments'].append(enr(4))))
        pg.wait_for_timeout(3500); same(pg, 'ochiq turganda kelgan o‘quvchi va to‘lov grafikda', '3 nafar', '350,000 so‘m')
        # 3) alohida-alohida
        other(cl, FIN, lambda d: d['payments'].insert(0, pay(5, 25000))); pg.wait_for_timeout(3500); same(pg, 'faqat to‘lov kelganda tushum grafigi yangilanadi', '3 nafar', '375,000 so‘m')
        other(cl, DS, lambda d: (d['people'].append(person(5)), d['enrollments'].append(enr(5)))); pg.wait_for_timeout(3500); same(pg, 'faqat o‘quvchi kelganda o‘quvchilar grafigi yangilanadi', '4 nafar', '375,000 so‘m')
        # 4) direktorning o'zi (panel ishlatadigan hodisalar bilan)
        pg.evaluate("""([p,e,x])=>{DirectorStore.data.people.push(p);DirectorStore.data.enrollments.push(e);DirectorStore.save();const k='newActionFinanceMockV1',f=JSON.parse(localStorage.getItem(k));f.payments.unshift(x);localStorage.setItem(k,JSON.stringify(f));document.dispatchEvent(new CustomEvent('director:finance-changed'))}""", [person(6), enr(6), pay(6, 40000)])
        pg.wait_for_timeout(400); a = pg.evaluate(SEE); ck('direktor o‘zi qo‘shgach darhol grafikda', last(a, 'students', '26-mikrorayon') == '5 nafar' and last(a, 'revenue', '26-mikrorayon') == '415,000 so‘m', (a['students'][-1:], a['cards']))
        pg.wait_for_timeout(2500)
        pg.evaluate("""()=>{const k='newActionFinanceMockV1',f=JSON.parse(localStorage.getItem(k));f.payments=f.payments.filter(x=>x.id!=='pay6');localStorage.setItem(k,JSON.stringify(f));document.dispatchEvent(new CustomEvent('director:finance-changed'))}""")
        pg.wait_for_timeout(2500); same(pg, 'to‘lov o‘chirilsa grafik ham kamayadi', '5 nafar', '375,000 so‘m')
        # 5) oldingi oy tanlangan
        n0 = len(pg.evaluate(SEE)['students'])
        pg.evaluate("v=>{const s=[...document.querySelectorAll('select')].find(x=>x.id!=='daily-month'&&[...x.options].some(o=>o.value===v)&&/Joriy oy/.test(x.options[0].textContent));s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}", PM); pg.wait_for_timeout(200)
        n1 = len(pg.evaluate(SEE)['students']); other(cl, FIN, lambda d: d['payments'].insert(0, pay(7, 60000, 'A 1', PM + '-12'))); pg.wait_for_timeout(3500); a = pg.evaluate(SEE)
        ck('oldingi oy tanlangan bo‘lsa o‘sha oygacha qoladi va yangilanadi', n1 == n0 - 2 and len(a['students']) == n1 and last(a, 'revenue', '26-mikrorayon') == '60,000 so‘m', (n0, n1, len(a['students']), a['revenue'][-3:]))
        # 6) bekorga qayta chizilmaydi
        pg.evaluate("()=>{const p=document.querySelector('.compare-panel .chart-point');p.focus();window.__p=p;document.dispatchEvent(new CustomEvent('director:data-changed'));document.dispatchEvent(new CustomEvent('director:finance-changed'))}")
        ck('o‘zgarish bo‘lmasa grafik joyida, ochiq izoh yopilmaydi', pg.evaluate("()=>__p.isConnected&&!document.querySelector('.compare-panel .compare-tooltip').hidden"))
        # 7) CRMdan oldingi oylar soni (newActionHistoryStatsV1); joriy oy CRMdan
        CM = TD[:7]; live = last(pg.evaluate(SEE), 'students', '26-mikrorayon')
        cl.db['newActionHistoryStatsV1'] = {'data': jsonb({'students': {'26-mikrorayon': {PM: 211, CM: 999}, '21-mikrorayon': {PM: 264}}}), 'version': 1}
        reopen(pg); reopen(pg); a = pg.evaluate(SEE)
        g = lambda br: [x.split(', ')[-1] for x in a['students'] if br in x]
        ck('o‘tgan oy soni grafikda, joriy oy jonli', g('26-mikrorayon')[-2:] == ['211 nafar', live] and g('21-mikrorayon')[-2] == '264 nafar', a['students'])
        HK = lambda f: [x for x in open(REPO + '/' + f + '.html', encoding='utf8').read().split('\n') if x.startswith(' hist:function')]
        for pn, sid, role in (('manager', 'M-1', 'manager'), ('admin', 'A-1', 'branch_admin')):
            r = pg.evaluate("([b,m])=>NA_STATS.students(b,m)", ['21-mikrorayon', PM]); ck(pn + ' hisobi bir xil kod', r == 264 and HK(pn) == HK('director') and len(HK(pn)) == 1, r)
        ck('JS xato yo‘q', not pg.errs, pg.errs[:3])
    finally:
        br.close(); srv.terminate()
print('\nXATOLAR: %d' % len(fails)); sys.exit(1 if fails else 0)
