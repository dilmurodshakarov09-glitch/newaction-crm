"""To'lov kartasi (pay-card.js + tools/sql/2027-01-pay-card.sql): direktor Sozlamalarda yozadi, o'quvchi «Mening balansim»da ko'radi va nusxalaydi.
Haqiqiy SQL funksiyalari (lokal Postgres), soxta ma'lumot va soxta karta raqamlari. python3 tests/paycard/pay_card_ui_test.py (rasmlar: SHOTS=/tmp/x)"""
import json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(R, 'tests', 'sync'))
from playwright.sync_api import sync_playwright
from fake_cloud import open_panel, CLIENT
from pg_cloud import start, PgCloud, DS
PORT = 8824; SHOT = os.environ.get('SHOTS'); fails = []
A, B, OKL = '0000111122223333', '4444555566667777', '0000000000000000'  # aniq soxta raqamlar
B26, B21 = '26-mikrorayon', '21-mikrorayon'


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:600], flush=True)
    if not c: fails.append(n)


def st(i, name, role, br, ph): return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'status': 'Faol', 'v': 1}


REG = {'history': [], 'list': [st('dddddddd', 'Dir', 'Direktor', 'Markaz', '+998907777777'), st('ffffffff', 'Mgr', 'Filial menejeri', B26, '+998906666666')]}
F, TD = time.strftime('%Y-%m-01'), time.strftime('%Y-%m-%d')
g = lambda n, b: {'days': ['mon'], 'name': n, 'time': '10:30', 'room': '1', 'price': 1, 'branch': b, 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': 'Ali', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}
en = lambda i, p, gr: {'id': i, 'personId': p, 'group': gr, 'status': 'Faol', 'joined': F, 'activatedAt': F, 'balance': 0, 'marks': {}}
SH = {'groups': [g('G1', B26), g('G2', B21)], 'people': [{'id': f'p{i}', 'name': n, 'phone': f'+998 91 000 00 0{i}', 'pin': '1', 'directions': ['Ingliz tili']} for i, n in [(1, 'Aziz'), (2, 'Bek'), (3, 'Ikki')]],
      'enrollments': [en('e1', 'p1', 'G1'), en('e2', 'p2', 'G2'), en('e3', 'p3', 'G1'), en('e4', 'p3', 'G2')], 'events': [], 'marketingShares': {}}
G = start('55482', {DS: SH, 'newActionStaffRegistryV1': REG, 'newActionDemoOffV1': 1, 'newActionFinanceMockV1': {'payments': [], 'expenses': [], 'debts': []}, 'newActionStudentAppV1': {'u': {}}, 'newActionKidsV1': {'daily': {}, 'grades': []}})
psql, U = G['psql'], G['U']
psql("create or replace function app_private.d9(t text) returns text language sql immutable as $$ select right(regexp_replace(coalesce(t,''),'\\D','','g'),9) $$")
for i in (1, 2, 3):
    U[f's{i}'] = f'99999999-0000-0000-0000-00000000000{i}'; psql(f"insert into public.profiles(id,role,full_name,phone) values('{U[f's{i}']}','student','S{i}','+99891000000{i}')")
psql(f=os.path.join(R, 'tools/sql/2027-01-pay-card.sql'))
CL = PgCloud(G, REG, {'dddddddd': 'dir', 'ffffffff': 'mgr', 'p1': 's1', 'p2': 's2', 'p3': 's3'})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', R], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
debt = {'balance': -300000, 'price': 480000, 'debts': [{'group': 'G1', 'enrId': 'e1', 'limit': '2099-01-01', 'promise': ''}], 'sched': [], 'ledger': []}


def student(br, pid, led=None, lang='uz', seed=None, scheme='light'):
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, color_scheme=scheme, permissions=['clipboard-read', 'clipboard-write'], device_scale_factor=2 if SHOT else 1)
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    js = CLIENT.replace('%PORT%', str(PORT)).replace('%UID%', 'u-' + pid)
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.fulfill(body=js, content_type='text/javascript') if 'supabase' in r.request.url else r.abort())
    pg.route('**/__cloud', CL.route({'sid': pid, 'role': 'student', 'branch': '', 'profile': {'id': 'u-' + pid, 'full_name': pid, 'phone': '+99891000000' + pid[1], 'role': 'student', 'active': True}}))
    s = {'newActionDemoOffV1': '1', DS: SH, 'newActionStudentAppV1': {'v10': 1, 'u': {}}, 'newActionKidsV1': {'daily': {}, 'grades': []}, 'naUiLang': lang, **({'newActionStudentLedgerV1': {'by': {pid: led}}} if led else {})}
    pg.add_init_script("(()=>{const s=%s;if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}sessionStorage.setItem('naStudentSession','%s')})()" % (json.dumps(s), pid))
    pg.goto(f'http://127.0.0.1:{PORT}/student.html'); pg.wait_for_timeout(3500); nav(pg, 'balance'); pg.wait_for_timeout(900); return pg


def nav(pg, p): pg.evaluate("p=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.append(b);b.click();b.remove()}", p); pg.wait_for_timeout(300)
def shot(pg, n):
    if SHOT: pg.wait_for_timeout(300); pg.screenshot(path=f'{SHOT}/{n}.png')
def box(pg): return pg.locator('[data-paycard]').inner_text() if pg.locator('[data-paycard]').count() else None
def refresh(pg): pg.evaluate("()=>window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(900)
def clip(pg): return pg.evaluate('()=>navigator.clipboard.readText()')


with sync_playwright() as pw:
    br = pw.chromium.launch()
    s1 = student(br, 'p1', debt)
    ck('karta kiritilmagan: o‘quvchida blok umuman chiqmaydi', box(s1) == '' and '💳' not in s1.locator('#v').inner_text(), box(s1))

    d = open_panel(br, CL, PORT, 'director', 'dddddddd', 'super_admin', 'Markaz', fast=1)
    d.evaluate("()=>showDirectorView('settings')"); d.wait_for_timeout(400); d.click('[data-settings-tab=card]'); d.wait_for_selector('[data-pc-form]', timeout=8000)
    ck('direktor: 2 filial, ikkalasi bo‘sh', d.locator('[data-pc-form]').count() == 2 and d.locator('#settings-content').inner_text().count('Kiritilmagan') == 2)
    f = f'[data-pc-form="{B26}"]'
    d.fill(f + ' [name=num]', '0000 1111'); d.click(f + ' [type=submit]')
    ck('to‘liq bo‘lmagan raqam rad', '16 ta raqam' in d.locator(f + ' [data-pc-err]').inner_text() and d.locator('dialog[open]').count() == 0)
    d.fill(f + ' [name=num]', ''); d.type(f + ' [name=num]', A + '9'); ck('yozilganda 4 tadan ajraladi, 16 tadan oshmaydi', d.input_value(f + ' [name=num]') == '0000 1111 2222 3333', d.input_value(f + ' [name=num]'))
    d.evaluate("f=>{const i=document.querySelector(f+' [name=num]');i.setSelectionRange(4,4)}", f); d.press(f + ' [name=num]', 'Backspace'); d.type(f + ' [name=num]', '0')
    ck('o‘rtasini tuzatganda kursor sakramaydi', d.input_value(f + ' [name=num]') == '0000 1111 2222 3333', d.input_value(f + ' [name=num]'))
    d.click(f + ' [type=submit]'); ck('egasiz rad', 'egasining ismi' in d.locator(f + ' [data-pc-err]').inner_text())
    d.fill(f + ' [name=holder]', ' <b>Test</b>  Egasi '); shot(d, 'dir-form'); d.click(f + ' [type=submit]')
    ck('saqlashdan oldin tasdiq oynasi: raqam va ogohlantirish', d.locator('dialog[open] [data-pc-check]').inner_text() == '0000 1111 2222 3333' and d.locator('dialog[open] [data-pc-warn]').count() == 1, d.locator('dialog[open]').inner_text()); shot(d, 'dir-confirm')
    ck('tasdiqlanmaguncha bazaga yozilmaydi', psql('select count(*) from app_private.pay_cards') == '0')
    d.click('dialog[open] [data-pc-yes]'); d.wait_for_timeout(900)
    ck('tasdiqlangach saqlandi, oyna yopildi', psql(f"select num from app_private.pay_cards where branch='{B26}'") == A and d.locator('dialog[open]').count() == 0 and 'O‘quvchilarga ko‘rinadi' in d.locator(f).inner_text(), d.locator('#settings-content').inner_text())
    ck('tarixda ko‘rinadi, raqam to‘liq emas', d.locator('[data-pc-log]').count() == 1 and '•••• 3333' in d.locator('[data-pc-log]').inner_text() and '1111' not in d.locator('[data-pc-log]').inner_text(), d.locator('[data-pc-log]').all_inner_texts())
    d.evaluate("()=>document.dispatchEvent(new Event('director:settings-changed'))"); d.click('[data-settings-tab=holidays]'); d.click('[data-settings-tab=card]'); d.wait_for_selector('[data-pc-form]')
    ck('boshqa tabga o‘tib qaytganda karta joyida', d.input_value(f + ' [name=num]') == '0000 1111 2222 3333' and d.input_value(f + ' [name=holder]') == '<b>Test</b> Egasi'); shot(d, 'dir-saved')
    ck('raqam brauzer xotirasida va app_state’da yo‘q', d.evaluate("a=>!JSON.stringify({...localStorage}).replace(/\\D/g,' ').includes(a)", A) and psql(f"select count(*) from app_private.app_state_store where data::text like '%{A}%'") == '0')

    refresh(s1); t = box(s1)
    ck('o‘quvchi (sana tanlanmagan, 🔒 holat): karta ko‘rinadi, 4 tadan', '🔒' in s1.locator('#v').inner_text() and '0000 1111 2222 3333' in t and '<b>Test</b> Egasi' in t and 'Karta egasi' in t, t); shot(s1, 'stu-debt')
    ck('filial nomi bitta karta bo‘lsa chiqmaydi', B26 not in t)
    s1.click('[data-pc-copy]'); s1.wait_for_timeout(200); ck('Nusxalash: faqat raqamlar, «Nusxalandi»', clip(s1) == A and 'Nusxalandi' in box(s1), (clip(s1), box(s1))); shot(s1, 'stu-copied')
    s1.wait_for_timeout(2700); ck('tugma matni qaytdi', 'Nusxalandi' not in box(s1) and 'Nusxalash' in box(s1))
    s1.evaluate("()=>navigator.clipboard.writeText('x')"); s1.click('[data-pc-num]'); s1.wait_for_timeout(200); ck('raqamning o‘zini bosganda ham nusxalanadi', clip(s1) == A, clip(s1))
    s1.evaluate("()=>{window.__c='';Object.defineProperty(navigator,'clipboard',{configurable:true,value:undefined});document.addEventListener('copy',()=>{window.__c=document.activeElement.value||String(getSelection())})}"); s1.click('[data-pc-copy]'); s1.wait_for_timeout(200)
    ck('clipboard API yo‘q eski telefonda ham nusxalanadi', s1.evaluate('()=>window.__c') == A and 'Nusxalandi' in box(s1), s1.evaluate('()=>window.__c'))
    ck('sahifa yon tomonga siljimaydi (390 px)', s1.evaluate('()=>document.documentElement.scrollWidth<=innerWidth'))
    s2 = student(br, 'p2'); ck('boshqa filial o‘quvchisi 26-filial kartasini ko‘rmaydi (to‘lov ma’lumoti yo‘q holat)', box(s2) == '', box(s2))

    f2 = f'[data-pc-form="{B21}"]'; d.fill(f2 + ' [name=num]', OKL); d.fill(f2 + ' [name=holder]', 'Ikkinchi Egasi'); d.click(f2 + ' [type=submit]')
    ck('qoidaga mos raqamda ogohlantirish yo‘q', d.locator('dialog[open] [data-pc-warn]').count() == 0); d.click('dialog[open] [data-x] >> nth=1'); ck('«Orqaga» — saqlanmaydi', psql(f"select count(*) from app_private.pay_cards where branch='{B21}' and num<>''") == '0')
    d.fill(f2 + ' [name=num]', B); d.click(f2 + ' [type=submit]'); d.click('dialog[open] [data-pc-yes]'); d.wait_for_timeout(900)
    refresh(s2); ck('to‘lov ma’lumoti yuklanmagan o‘quvchida ham karta chiqadi', '4444 5555 6666 7777' in box(s2), box(s2))
    s3 = student(br, 'p3', {**debt, 'balance': 0, 'debts': []}, scheme='dark'); t = box(s3); ck('ikki filialda o‘qisa: ikkala karta, filial nomi bilan; qarz yo‘q holat', all(x in t for x in [B26, B21, '0000 1111', '4444 5555']) and 'tarixi' in s3.locator('#v').inner_text(), t); shot(s3, 'stu-two-dark')
    s3.locator('[data-pc-copy]').nth(0).click(); s3.wait_for_timeout(200); ck('har tugma o‘z kartasini nusxalaydi', clip(s3) == B, clip(s3))

    for lang, words in (('ru', ['Карта для оплаты', 'Владелец карты', 'Скопировать', 'Скопировано']), ('kaa', ['Tólem ushın karta', 'Karta iyesi', 'Kóshirip alıw', 'Kóshirip alındı'])):
        s = student(br, 'p1', debt, lang); t = box(s); s.click('[data-pc-copy]'); s.wait_for_timeout(300); t += box(s)
        ck(f'{lang}: tarjima va nusxalash', all(w.lower() in t.lower() for w in words) and clip(s) == A and 'administrator kiritgandan' not in t, t); shot(s, 'stu-' + lang); ck(f'{lang}: JS xato yo‘q', not s.errs, s.errs); s.context.close()

    d.click(f + ' [data-pc-off]'); d.click('dialog[open] [data-pc-yes]'); d.wait_for_timeout(900); refresh(s1)
    ck('olib tashlansa o‘quvchida blok yo‘qoladi', box(s1) == '' and 'Kiritilmagan' in d.locator(f).inner_text(), box(s1))
    psql("drop function public.pay_cards_get() cascade"); d.click('[data-settings-tab=holidays]'); d.click('[data-settings-tab=card]'); d.wait_for_timeout(700)
    ck('server xatosida direktor aniq xabar ko‘radi', 'yuklanmadi' in d.locator('#settings-content').inner_text() and d.locator('[data-pc-again]').count() == 1)
    m = open_panel(br, CL, PORT, 'manager', 'ffffffff', 'manager', B26, fast=1); m.evaluate("()=>showDirectorView('settings')"); m.wait_for_timeout(500)
    ck('menejerda «To‘lov kartasi» bo‘limi yo‘q', m.locator('[data-settings-tab]').count() >= 2 and m.locator('[data-settings-tab=card]').count() == 0)
    for n, p in (('o‘quvchi', s1), ('o‘quvchi 2', s2), ('o‘quvchi 3', s3), ('direktor', d), ('menejer', m)): ck(f'{n}: JS xato yo‘q', not p.errs, p.errs)
    br.close()
srv.terminate(); print('FAILS:', fails); sys.exit(1 if fails else 0)
