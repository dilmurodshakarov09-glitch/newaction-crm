"""Bulutga saqlash: ortiqcha yozuvlar va saqlanmagan o'zgarish ko'rinishi (soxta bulut).
Ishga tushirish: python3 tests/sync/save_load_test.py
 1) hech narsa o'zgarmasa balans/reyting nusxasi qayta-qayta yozilmaydi (direktor + menejer + admin bir vaqtda);
 2) haqiqiy o'zgarish balans nusxasiga bir marta yoziladi va to'g'ri bo'ladi, boshqa filial nusxasiga tegilmaydi;
 3) ikki xodim bir vaqtda saqlasa — ikkalasining o'zgarishi ham qoladi;
 4) server band/aloqa yo'q/ruxsat yo'q bo'lsa — sababi va bo'limi ekranda, keyin o'zi saqlanadi."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
from fake_cloud import Cloud, open_panel, DS, LEDGER, PUB
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = int(os.environ.get('PORT_', 8811))
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:500], flush=True)
    if not c: fails.append(n)


def st(i, name, role, br, ph):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': '+998 90 000 00 ' + ph, 'branch': br, 'status': 'Faol', 'v': 1}


F, TD = time.strftime('%Y-%m-01'), time.strftime('%Y-%m-%d')
REG = {'history': [], 'list': [st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '01'), st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '02'), st('A-021', 'Test Admin', 'Administrator', '21-mikrorayon', '03'),
                               st('T-1', 'Ustoz Bir', 'O‘qituvchi', '26-mikrorayon', '04'), st('T-2', 'Ustoz Ikki', 'O‘qituvchi', '21-mikrorayon', '05')]}
grp = lambda n, b, t, i: {'days': ['tue', 'thu', 'sat'], 'name': n, 'time': '10:30', 'room': '1', 'price': 480000, 'branch': b, 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': t, 'teacherId': i,
                          'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}
SH = {'groups': [grp('A 1', '26-mikrorayon', 'Ustoz Bir', 'T-1'), grp('B 1', '21-mikrorayon', 'Ustoz Ikki', 'T-2')],
      'people': [{'id': 'p%d' % i, 'name': 'Oquvchi %d' % i, 'phone': '+998 90 111 22 %02d' % i, 'directions': ['Ingliz tili']} for i in range(1, 7)],
      'enrollments': [{'id': 'e%d' % i, 'group': 'A 1' if i <= 3 else 'B 1', 'joined': F, 'activatedAt': F, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}} for i in range(1, 7)],
      'events': [], 'marketingShares': {}}
PAY = {'id': 'pay1', 'personId': 'p1', 'group': 'A 1', 'date': F, 'amount': 200000, 'method': 'Naqd', 'purpose': 'Kurs to‘lovi', 'kind': 'course', 'createdAt': F + 'T10:00:00.000Z', 'branch': '26-mikrorayon'}
DB = lambda: {DS: json.loads(json.dumps(SH)), 'newActionStaffRegistryV1': REG, 'newActionDemoOffV1': 1, 'newActionFinanceMockV1': {'payments': [PAY], 'expenses': [], 'debts': []}}
TRIO = [('director', 'D-001', 'super_admin', 'Markaz'), ('manager', 'FM-026', 'manager', '26-mikrorayon'), ('admin', 'A-021', 'admin', '21-mikrorayon')]
CLICK = "()=>document.body.dispatchEvent(new MouseEvent('click',{bubbles:true}))"
BAR = "()=>{const b=document.getElementById('naSyncSave');return b&&b.offsetParent!==null||b&&getComputedStyle(b).position==='fixed'?b.innerText:''}"
BADGE = "()=>{const b=document.getElementById('naCloudBadge');return b?b.textContent:''}"


def pump(pages, ms):
    for _ in range(int(ms / 100)):
        for p in pages: p.wait_for_timeout(100 / len(pages))


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        # ---------- 1-3: uch panel birga
        cl = Cloud(DB())
        pages = [open_panel(br, cl, PORT, *t) for t in TRIO]
        d, m, a = pages
        pump(pages, 9000)
        for _ in range(2):
            for p in pages: p.evaluate(CLICK)
            pump(pages, 4000)
        led = cl.db.get(LEDGER, {}).get('data', {}).get('by', {})
        ck('balans nusxasi hamma o‘quvchi uchun bor', sorted(led) == ['p%d' % i for i in range(1, 7)], sorted(led))
        w0, p0 = dict(cl.writes), len(cl.puts)
        for _ in range(6):
            for p in pages: p.evaluate(CLICK)
            pump(pages, 4000)
        dw = lambda k: cl.writes.get(k, 0) - w0.get(k, 0)
        ck('1: o‘zgarishsiz 6 marta bosilganda balans nusxasi yozilmadi', dw(LEDGER) == 0, dw(LEDGER))
        ck('1: o‘zgarishsiz reyting nusxasi yozilmadi', dw(PUB) == 0, dw(PUB))
        ck('1: umuman ortiqcha yozish urinishi yo‘q', len(cl.puts) == p0, cl.puts[p0:p0 + 20])
        # 2) haqiqiy o'zgarish: admin (21) yangi qarz yozadi
        before = json.dumps(cl.db[LEDGER]['data']['by']['p1'], sort_keys=True)
        w0 = dict(cl.writes)
        a.evaluate("()=>{const f=JSON.parse(localStorage.getItem('newActionFinanceMockV1'));f.payments.push({id:'pay2',personId:'p4',group:'B 1',date:'%s',amount:300000,method:'Naqd',purpose:'Kurs to‘lovi',kind:'course',createdAt:'%sT11:00:00.000Z',branch:'21-mikrorayon'});localStorage.setItem('newActionFinanceMockV1',JSON.stringify(f));const e=DirectorStore.data.enrollments.find(x=>x.id==='e4');e.balance=(e.balance||0)+300000;DirectorStore.save()}" % (F, F))
        a.evaluate(CLICK); pump(pages, 5000)
        for _ in range(3):
            for p in pages: p.evaluate(CLICK)
            pump(pages, 4000)
        b4 = cl.db[LEDGER]['data']['by']['p4']
        ck('2: to‘lov balans nusxasiga tushdi', any(x['amount'] == 300000 for x in b4['ledger']), b4)
        ck('2: balans nusxasi 1 marta yozildi (har panel qayta yozmadi)', dw(LEDGER) == 1, dw(LEDGER))
        ck('2: boshqa filial o‘quvchisining nusxasi o‘zgarmadi', json.dumps(cl.db[LEDGER]['data']['by']['p1'], sort_keys=True) == before)
        # 3) bir vaqtda ikki xodim
        c0 = cl.conflicts.get(DS, 0)
        d.evaluate("()=>{DirectorStore.data.enrollments.find(x=>x.id==='e1').marks['%s']='present';DirectorStore.event('note',{personId:'p1',text:'direktor yozdi'});DirectorStore.save()}" % TD)
        m.evaluate("()=>{DirectorStore.data.enrollments.find(x=>x.id==='e2').marks['%s']='absent';DirectorStore.event('note',{personId:'p2',text:'menejer yozdi'});DirectorStore.save()}" % TD)
        pump(pages, 6000)
        s = cl.db[DS]['data']; mk = {e['id']: e['marks'] for e in s['enrollments']}
        ck('3: konflikt bo‘ldi va avtomatik birlashtirildi', cl.conflicts.get(DS, 0) > c0 and mk['e1'] == {TD: 'present'} and mk['e2'] == {TD: 'absent'}, (cl.conflicts, mk))
        ck('3: ikkala hodisa ham bor', {'direktor yozdi', 'menejer yozdi'} <= {e.get('text') for e in s['events']})
        for p, t in zip(pages, TRIO): ck(t[0] + ': JS xato yo‘q', not p.errs, p.errs)
        for p in pages: p.context.close()
        # ---------- 4: saqlanmagan o'zgarish ko'rinishi, har panelda
        for t in TRIO:
            cl = Cloud(DB()); p = open_panel(br, cl, PORT, *t, fast=1); p.wait_for_timeout(6000)
            ck(t[0] + ' 4: muammosiz holatda ogohlantirish yo‘q', p.evaluate(BAR) == '', p.evaluate(BAR))
            cl.fail = lambda w, k: {'message': 'canceling statement due to statement timeout', 'code': '57014'} if k in (LEDGER, PUB) else None
            p.evaluate("()=>localStorage.setItem('newActionStudentLedgerV1',JSON.stringify({at:5,by:{p1:{balance:7}}}))"); p.wait_for_timeout(9000)
            ck(t[0] + ' 4: avtomatik nusxa kechiksa xodim bezovta qilinmaydi', p.evaluate(BAR) == '', p.evaluate(BAR))
            cl.fail = lambda w, k: {'message': 'canceling statement due to statement timeout', 'code': '57014'}
            p.evaluate("()=>{DirectorStore.event('note',{personId:'p5',text:'band payt'});DirectorStore.save()}"); p.wait_for_timeout(9500)
            tx = p.evaluate(BAR)
            ck(t[0] + ' 4: server band — bo‘lim nomi va «saqlanmadi» ko‘rinadi', 'hali saqlanmadi' in tx and 'Guruhlar va o‘quvchilar' in tx and 'yopmang' in tx, tx)
            ck(t[0] + ' 4: yuqoridagi belgi ham «saqlanmadi» deydi', 'Saqlanmadi' in p.evaluate(BADGE), p.evaluate(BADGE))
            cl.fail = None
            p.locator('#naSyncSave button').click(); p.wait_for_timeout(2500)
            ck(t[0] + ' 4: «Hozir yuborish» bosilganda saqlandi', any(e.get('text') == 'band payt' for e in cl.db[DS]['data']['events']))
            p.wait_for_timeout(3500)
            ck(t[0] + ' 4: saqlangach ogohlantirish yopildi', p.evaluate(BAR) == '' and 'Saqlandi' in p.evaluate(BADGE), (p.evaluate(BAR), p.evaluate(BADGE)))
            # ruxsat yo'q
            cl.fail = lambda w, k: {'message': 'Ruxsat yo‘q', 'code': '42501'} if k == 'newActionTasksV2' else None
            p.evaluate("()=>localStorage.setItem('newActionTasksV2',JSON.stringify({tasks:[{id:'t1',title:'x'}]}))"); p.wait_for_timeout(3000)
            tx = p.evaluate(BAR)
            ck(t[0] + ' 4: ruxsat yo‘qligi alohida aytiladi (darhol)', 'ruxsat' in tx.lower() and 'Topshiriqlar' in tx, tx)
            p.evaluate("()=>{DirectorStore.event('note',{personId:'p5',text:'boshqa bolim'});DirectorStore.save()}"); p.wait_for_timeout(3000)
            ck(t[0] + ' 4: bitta bo‘lim rad etilsa ham boshqalari saqlanadi', any(e.get('text') == 'boshqa bolim' for e in cl.db[DS]['data']['events']))
            ck(t[0] + ' 4: JS xato yo‘q', not p.errs, p.errs)
            cl.fail = None; p.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
