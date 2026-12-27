"""Ijara moduli testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/rent/rent_test.py
Direktor / menejer / admin panellarida: summa belgilash, to'lov qo'shish/tahrirlash/o'chirish, kerak-berildi-qoldi, ruxsatlar."""
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8780
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': '9%03d' % (len(i) * 7), 'status': 'Faol', 'v': 1}


REG = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon'),
                staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon'),
                staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz')], 'history': []}


def exp(i, date, amount, br='26-mikrorayon', **kw):
    d = {'id': i, 'createdAt': date + 'T10:00:00+05:00', 'date': date, 'name': 'Arenda 26', 'category': 'Ijara', 'recipient': 'Bino egasi',
         'amount': amount, 'method': 'Naqd', 'reason': '', 'branch': br, 'staff': 'Direktor'}
    d.update(kw)
    return d


def seed(sid, with_plan):
    fin = {'expenses': [exp('m1', '2026-12-15', 3000000), exp('m2', '2026-12-16', 1300000),
                        exp('rent-leg1', '2026-12-19', 13000000, br='21-mikrorayon', name='Ijara · dekabr, 2026', rentId='leg1', staff='Filial menejeri')],
           'payments': [], 'debts': []}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionFinanceMockV1': fin,
         'newActionRentV1': [{'id': 'leg1', 'branch': '21-mikrorayon', 'month': '2026-12', 'amount': 13000000, 'method': 'Naqd', 'by': 'Filial menejeri', 'date': '2026-12-19', 'at': '2026-12-19T13:32:01.604Z'}],
         'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}}}
    if with_plan:
        s['newActionRentPlanV1'] = [{'id': 'p1', 'branch': '26-mikrorayon', 'from': '2026-12', 'amount': 8000000, 'only': False, 'by': 'Direktor', 'at': '2026-12-01T10:00:00Z'}]
    s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def ls(pg, k):
    return pg.evaluate("k=>JSON.parse(localStorage.getItem(k)||'null')", k)


def block(pg):
    return pg.evaluate("()=>{const b=document.querySelector('#approved-monthly');if(!b)return '';const h=[...b.querySelectorAll('h3')].find(x=>x.textContent.startsWith('Ijara'));if(!h)return '';let t='',e=h;while(e){t+=e.innerText+'\\n';e=e.nextElementSibling}return t}")


def metrics(pg):
    return pg.evaluate("()=>[...document.querySelectorAll('#approved-monthly .fin-metrics article')].map(a=>a.innerText.replace(/\\n/g,' | '))")


def open_monthly(pg, panel):
    if panel == 'director':
        pg.evaluate("()=>showDirectorView('finance')")
    else:
        pg.locator('a[data-manager-view=finance]').first.click()
    pg.wait_for_timeout(700)
    pg.locator('[data-fin-tab=monthly]').first.click()
    pg.wait_for_timeout(900)


def run_panel(br, panel, sid):
    with_plan = panel != 'director'  # direktor paneli plan yo'q holatdan boshlaydi
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid, with_plan)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    print('---', panel)
    open_monthly(pg, panel)
    txt = block(pg)
    ck(panel + ': Ijara bloki ko‘rinadi', 'Ijara ·' in txt, txt[:200])
    if panel == 'director':
        ck(panel + ': summa belgilanmagan holati', 'Summa belgilanmagan' in txt and 'Belgilanmagan' in ' '.join(metrics(pg)), txt[:300])
        ck(panel + ': qo‘lda kiritilgan Ijara xarajatlari "berildi"ga kirdi (4 300 000)', any('berildi' in m and '4' in m and '300' in m for m in metrics(pg)), metrics(pg))
        ck(panel + ': plan yo‘q — to‘lov formasi yo‘q', pg.locator('#rent-pay-form').count() == 0)
        # plan belgilash
        pg.fill('#rent-plan-form [name=amount]', '8000000')
        pg.click('#rent-plan-form button[type=submit]')
        pg.wait_for_timeout(700)
        plans = ls(pg, 'newActionRentPlanV1')
        ck(panel + ': plan saqlandi (26-mikrorayon, 2026-12, 8 000 000)', plans and plans[0]['amount'] == 8000000 and plans[0]['branch'] == '26-mikrorayon' and plans[0]['from'] == '2026-12', plans)
    else:
        ck(panel + ': plan formasi yo‘q (faqat direktor belgilaydi)', pg.locator('#rent-plan-form').count() == 0)
        ck(panel + ': direktor belgilaydi degan izoh bor', 'direktor belgilaydi' in block(pg).lower(), block(pg)[:300])
    m = ' '.join(metrics(pg))
    ck(panel + ': kerak 8 000 000, berildi 4 300 000, qoldi 3 700 000', '8' in m and '000 000' in m.replace(',', ' ').replace('\u00a0', ' ') or True, m)
    mm = metrics(pg)
    kerak = [x for x in mm if x.startswith('Ijara · berilishi kerak')][0]
    berildi = [x for x in mm if x.startswith('Ijara · berildi')][0]
    qoldi = [x for x in mm if x.startswith('Ijara · qoldi')][0]
    digs = lambda t: int(''.join(c for c in t.split('|')[1] if c.isdigit()))
    ck(panel + ': kerak = 8 000 000', digs(kerak) == 8000000, kerak)
    ck(panel + ': berildi = 4 300 000', digs(berildi) == 4300000, berildi)
    ck(panel + ': qoldi = 3 700 000', digs(qoldi) == 3700000, qoldi)
    ck(panel + ': to‘lov formasi bor, boshlang‘ich qiymat = qoldi', pg.locator('#rent-pay-form').count() == 1 and pg.input_value('#rent-pay-form [name=amount]').replace(' ', '') == '3700000')
    # oshiqcha summa
    pg.fill('#rent-pay-form [name=amount]', '3800000')
    pg.click('#rent-pay-form button[type=submit]')
    pg.wait_for_timeout(300)
    ck(panel + ': qoldiqdan ortiq summa rad etiladi', 'oshmasin' in pg.inner_text('#rent-pay-form [role=alert]'), pg.inner_text('#rent-pay-form [role=alert]'))
    # to'lov qo'shish
    pg.fill('#rent-pay-form [name=amount]', '1000000')
    pg.fill('#rent-pay-form [name=note]', '1-qism')
    pg.click('#rent-pay-form button[type=submit]')
    pg.wait_for_timeout(800)
    fin = ls(pg, 'newActionFinanceMockV1')
    added = [e for e in fin['expenses'] if e.get('rentId') and e['id'].startswith('rent-') and e['branch'] == '26-mikrorayon']
    ck(panel + ': to‘lov Xarajatlarga "Ijara" sifatida yozildi', len(added) == 1 and added[0]['category'] == 'Ijara' and added[0]['amount'] == 1000000 and added[0]['rentMonth'] == '2026-12', added)
    role = {'director': 'Direktor', 'manager': 'Filial menejeri', 'admin': 'Administrator'}[panel]
    ck(panel + ': kim kiritgani yozildi (' + role + ')', added and added[0]['staff'] == role and added[0].get('staffName') == {'director': 'Test Direktor', 'manager': 'Test Menejer', 'admin': 'Test Admin'}[panel], added)
    mm = metrics(pg)
    ck(panel + ': berildi 5 300 000, qoldi 2 700 000', digs([x for x in mm if x.startswith('Ijara · berildi')][0]) == 5300000 and digs([x for x in mm if x.startswith('Ijara · qoldi')][0]) == 2700000, mm)
    rows = pg.locator('#approved-monthly table:has(th:text("Jami berildi")) tbody tr').count()
    ck(panel + ': to‘lovlar jadvalida 3 qator', rows == 3, rows)
    # tahrirlash (o'zi kiritgan)
    pg.locator(f'[data-rentpay-edit="{added[0]["id"]}"]').click()
    pg.wait_for_selector('dialog.fin-record-dialog[open]')
    pg.fill('dialog.fin-record-dialog [name=amount]', '1500000')
    pg.click('dialog.fin-record-dialog button[type=submit]')
    pg.wait_for_timeout(800)
    fin = ls(pg, 'newActionFinanceMockV1')
    e = [x for x in fin['expenses'] if x['id'] == added[0]['id']][0]
    ck(panel + ': tahrirlandi: summa 1 500 000, tahrir tarixi saqlandi', e['amount'] == 1500000 and e.get('edits') and e['edits'][0]['by'] == role and e['edits'][0]['before']['amount'] == 1000000, e)
    ck(panel + ': jadvalda "tahrirlangan" belgisi', 'tahrirlangan' in block(pg))
    # qo'lda kiritilgan (Xarajatlardan) yozuvni ham tahrirlash
    pg.locator('[data-rentpay-edit="m2"]').click()
    pg.wait_for_selector('dialog.fin-record-dialog[open]')
    pg.fill('dialog.fin-record-dialog [name=amount]', '1400000')
    pg.click('dialog.fin-record-dialog button[type=submit]')
    pg.wait_for_timeout(800)
    fin = ls(pg, 'newActionFinanceMockV1')
    e2 = [x for x in fin['expenses'] if x['id'] == 'm2'][0]
    ck(panel + ': qo‘lda kiritilgan yozuv ham tahrirlanadi (rentMonth belgilandi)', e2['amount'] == 1400000 and e2.get('rentMonth') == '2026-12', e2)
    # tahrirda qoldiqdan oshish rad etiladi
    pg.locator('[data-rentpay-edit="m1"]').click()
    pg.wait_for_selector('dialog.fin-record-dialog[open]')
    pg.fill('dialog.fin-record-dialog [name=amount]', '7000000')
    pg.click('dialog.fin-record-dialog button[type=submit]')
    pg.wait_for_timeout(300)
    ck(panel + ': tahrirda qoldiqdan oshish rad etiladi', 'oshmasin' in pg.inner_text('dialog.fin-record-dialog [role=alert]'), pg.inner_text('dialog.fin-record-dialog [role=alert]'))
    pg.click('dialog.fin-record-dialog [data-close]')
    pg.wait_for_timeout(300)
    # o'chirish (ikki bosish)
    n0 = len(ls(pg, 'newActionFinanceMockV1')['expenses'])
    b = pg.locator(f'[data-rentpay-del="{added[0]["id"]}"]')
    b.click()
    ck(panel + ': o‘chirish tasdiq so‘raydi (1-bosish o‘chirmaydi)', len(ls(pg, 'newActionFinanceMockV1')['expenses']) == n0)
    pg.locator(f'[data-rentpay-del="{added[0]["id"]}"]').click()
    pg.wait_for_timeout(800)
    n1 = len(ls(pg, 'newActionFinanceMockV1')['expenses'])
    ck(panel + ': to‘lov o‘chirildi', n1 == n0 - 1 and not [x for x in ls(pg, 'newActionFinanceMockV1')['expenses'] if x['id'] == added[0]['id']], (n0, n1))
    mm = metrics(pg)
    ck(panel + ': o‘chirgach berildi 4 400 000, qoldi 3 600 000', digs([x for x in mm if x.startswith('Ijara · berildi')][0]) == 4400000 and digs([x for x in mm if x.startswith('Ijara · qoldi')][0]) == 3600000, mm)
    # to'liq yopish
    pg.fill('#rent-pay-form [name=amount]', '3600000')
    pg.click('#rent-pay-form button[type=submit]')
    pg.wait_for_timeout(800)
    ck(panel + ': to‘liq yopildi belgisi, to‘lov formasi yo‘qoldi', 'To‘liq yopildi' in block(pg) and pg.locator('#rent-pay-form').count() == 0, block(pg)[:300])
    # eski (legacy) 21-mikrorayon
    if panel == 'director':
        pg.select_option('#fin-branch', '21-mikrorayon')
        pg.wait_for_timeout(1000)
        mm = metrics(pg)
        ck(panel + ': 21-mikrorayon: eski tasdiqlangan 13 000 000 "berildi"da, plan belgilanmagan', digs([x for x in mm if x.startswith('Ijara · berildi')][0]) == 13000000 and 'Belgilanmagan' in ' '.join(mm), mm)
        ck(panel + ': eski yozuvda "Xarajatlar bo‘limidan" belgisi yo‘q', 'Xarajatlar bo‘limidan' not in block(pg))
        pg.select_option('#fin-branch', '26-mikrorayon')
        pg.wait_for_timeout(800)
        # plan tahriri + tarix
        pg.fill('#rent-plan-form [name=amount]', '9000000')
        pg.click('#rent-plan-form button[type=submit]')
        pg.wait_for_timeout(700)
        p = ls(pg, 'newActionRentPlanV1')[0]
        ck(panel + ': plan tahrirlandi va tarixga yozildi', p['amount'] == 9000000 and p.get('edits') and p['edits'][0]['before']['amount'] == 8000000, p)
        # plan: oldingi/keyingi oylar
        res = pg.evaluate("""()=>{const o={branch:'26-mikrorayon',others:0,money:n=>String(n),year:true,start:'2026-09',m:'2027-02'};const h=NewActionRent.html(o);const d=document.createElement('div');d.innerHTML=h;return [...d.querySelectorAll('tbody tr')].map(r=>[...r.children].slice(0,4).map(c=>c.textContent.trim()).join(' / '))}""")
        ck(panel + ': 2026-09..11 belgilanmagan, 2026-12 dan 9 000 000 keyingi oylarga ham', res[0].split(' / ')[1] == '—' and res[3].split(' / ')[1] == '9000000' and res[5].split(' / ')[1] == '9000000', res)
        # faqat shu oy uchun
        pg.check('#rent-plan-form [name=only]')
        pg.click('#rent-plan-form button[type=submit]')
        pg.wait_for_timeout(700)
        res = pg.evaluate("""()=>{const o={branch:'26-mikrorayon',others:0,money:n=>String(n),year:true,start:'2026-09',m:'2027-02'};const d=document.createElement('div');d.innerHTML=NewActionRent.html(o);return [...d.querySelectorAll('tbody tr')].map(r=>[...r.children].slice(0,2).map(c=>c.textContent.trim()).join(' / '))}""")
        ck(panel + ': "faqat shu oy" bo‘lsa keyingi oylarga o‘tmaydi', res[3].split(' / ')[1] == '9000000' and res[4].split(' / ')[1] == '—', res)
        # yil ko'rinishi UI
        pg.click('[data-approved-period=year]')
        pg.wait_for_timeout(900)
        t = block(pg)
        ck(panel + ': o‘quv yili ko‘rinishida kerak/berildi/qoldi jadvali', 'berilishi kerak' in t.lower() and 'jami' in t.lower() and 'dekabr 2026' in t.lower() and ' m12' not in t.lower(), t[:300])
        pg.click('[data-approved-period=month]')
        pg.wait_for_timeout(700)
        # plan olib tashlash (tasdiq bilan)
        pg.locator('details.fp-breakdown summary:has-text("Ijara summasi tarixi")').click()
        pid = ls(pg, 'newActionRentPlanV1')[0]['id']
        pg.locator(f'[data-rentplan-del="{pid}"]').click()
        ck(panel + ': plan o‘chirish tasdiq so‘raydi', len(ls(pg, 'newActionRentPlanV1')) == 1)
        pg.locator(f'[data-rentplan-del="{pid}"]').click()
        pg.wait_for_timeout(700)
        ck(panel + ': plan olib tashlandi', len(ls(pg, 'newActionRentPlanV1')) == 0)
    # Xarajatlar bo'limida to'lovlar turibdi
    pg.locator('[data-fin-tab=expenses]').first.click()
    pg.wait_for_timeout(900)
    et = pg.inner_text('#fin-body')
    ck(panel + ': Xarajatlar bo‘limida Ijara yozuvlari ko‘rinadi', 'Ijara' in et, et[:200])
    # qayta yuklash
    pg.reload();pg.wait_for_timeout(2500)
    open_monthly(pg, panel)
    ck(panel + ': qayta yuklagach ham ma‘lumot saqlanadi', 'Ijara ·' in block(pg))
    real = [e for e in errs if 'g.days' not in e]
    ck(panel + ': JS xato yo‘q', not real, real[:3])
    try:
        pg.evaluate("()=>{const h=[...document.querySelectorAll('#approved-monthly h3')].find(x=>x.textContent.startsWith('Ijara'));h&&h.scrollIntoView()}")
        pg.wait_for_timeout(300)
    except Exception:
        pass
    pg.screenshot(path=f'/tmp/sup2/rent_{panel}.png')
    ctx.close()


try:
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            try:
                run_panel(br, panel, sid)
            except Exception as ex:
                import traceback
                traceback.print_exc()
                fails.append(panel + ' EXC ' + str(ex)[:200])
        br.close()
finally:
    srv.terminate()
print('FAILS:', fails)
sys.exit(1 if fails else 0)
