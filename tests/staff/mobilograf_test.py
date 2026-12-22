"""Xodim qo'shish formasida «Mobilograf» tanlovi testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/staff/mobilograf_test.py
Direktor: Mobilograf tanlovi, avtomatik tavsif/filial, saqlash, tahrirlash, bulutga yuborish (soxta NACloud). Menejer: tanlov ko'rinmaydi."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8782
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


def seed(sid):
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG,
         'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}}}
    s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def reg(pg):
    return pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionStaffRegistryV1')||'null')")


def open_staff(pg, panel):
    if panel == 'director':
        pg.evaluate("()=>showDirectorView('staff')")
    else:
        pg.locator('a[data-manager-view=staff]').first.click()
    pg.wait_for_timeout(900)


def dlg(pg):
    return pg.locator('dialog.sx2-dialog[open]').last


def opts(pg):
    return dlg(pg).locator('select[name=role] option').all_inner_texts()


def fill_basic(pg, name, phone, pin='123456'):
    d = dlg(pg)
    d.locator('input[name=name]').fill(name)
    d.locator('input[name=phone]').fill(phone)
    d.locator('input[name=birth]').fill('2000-01-01')
    if pin:
        d.locator('input[name=pin]').fill(pin)


def run_director(br):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed('D-001')))
    pg.goto(f'http://127.0.0.1:{PORT}/director.html')
    pg.wait_for_timeout(2500)
    print('--- director')
    # soxta bulut: create-staff chaqiriqlarini yig'adi
    pg.evaluate("""()=>{window.__calls=[];window.NACloud=Object.assign({},window.NACloud,{available:()=>true,me:()=>({role:'super_admin'}),
      client:()=>({functions:{invoke:(n,o)=>{window.__calls.push({n,body:o.body});return Promise.resolve({data:{message:'saqlandi'}})}},rpc:()=>Promise.resolve({data:{}})})})}""")
    open_staff(pg, 'director')
    pg.locator('#st-add').click()
    pg.wait_for_timeout(300)
    o = opts(pg)
    ck('direktor: ro‘yxatda «Mobilograf» bor', 'Mobilograf' in o, o)
    ck('direktor: «Mobilograf» «Marketing xodimi» dan keyin turadi', 'Marketing xodimi' in o and o.index('Mobilograf') == o.index('Marketing xodimi') + 1, o)
    ck('direktor: «Direktor» tanlovi yo‘q', 'Direktor' not in o, o)
    d = dlg(pg)
    d.locator('select[name=role]').select_option('Mobilograf')
    pg.wait_for_timeout(200)
    ck('Mobilograf tanlanganda tavsif avtomatik «Mobilograf»', d.locator('input[name=position]').input_value() == 'Mobilograf')
    ck('tavsif qo‘lda o‘zgarmaydi (readonly)', d.locator('input[name=position]').evaluate('e=>e.readOnly') is True)
    ck('filial avtomatik «Markaz»', d.locator('select[name=branch]').input_value() == 'Markaz')
    ck('izoh (mobilograf paneli) ko‘rinadi', d.locator('[data-mob-hint]').is_visible())
    fill_basic(pg, 'Test Mobilograf', '90 111 22 33')
    d.locator('footer .primary').click()
    pg.wait_for_timeout(600)
    R = reg(pg)
    m = next((x for x in R['list'] if x['name'] == 'Test Mobilograf'), None)
    ck('saqlandi: rol «Marketing xodimi»', bool(m) and m['role'] == 'Marketing xodimi', m)
    ck('saqlandi: lavozim aynan «Mobilograf»', bool(m) and m['position'] == 'Mobilograf', m)
    ck('saqlandi: filial «Markaz», holat Faol', bool(m) and m['branch'] == 'Markaz' and m['status'] == 'Faol', m)
    ck('saqlandi: telefon formati', bool(m) and m['phone'] == '+998 90 111 22 33', m)
    ck('ro‘yxatda ko‘rinadi (rol + «Mobilograf» izohi)', 'Test Mobilograf' in pg.locator('#st-body').inner_text() and 'Mobilograf' in pg.locator('#st-body').inner_text())
    found = pg.evaluate("()=>{const m=window.NAContentPlan&&NAContentPlan.mobilograf();return m?m.name:null}")
    ck('haftalik kontent reja yangi mobilografni topadi', found == 'Test Mobilograf', found)
    calls = pg.evaluate('()=>window.__calls')
    c = [x for x in calls if x['body'].get('fullName') == 'Test Mobilograf']
    ck('bulutga create-staff yuborildi', len(c) >= 1, calls)
    if c:
        b = c[0]['body']
        ck('bulut: role=marketing, position=Mobilograf, filial yo‘q, faol', b['role'] == 'marketing' and b['position'] == 'Mobilograf' and b['branchName'] is None and b['active'] is True, b)
        ck('bulut: parol yuborildi (6 raqam)', b['password'] == '123456', b)
    # --- tahrirlash
    pg.wait_for_timeout(500)
    mid = m['id']
    pg.locator(f'[data-st-edit="{mid}"]').first.click()
    pg.wait_for_timeout(300)
    d = dlg(pg)
    ck('tahrirda select «Mobilograf» tanlangan', d.locator('select[name=role]').input_value() == 'Mobilograf', d.locator('select[name=role]').input_value())
    ck('tahrirda tavsif readonly «Mobilograf»', d.locator('input[name=position]').input_value() == 'Mobilograf' and d.locator('input[name=position]').evaluate('e=>e.readOnly') is True)
    pg.evaluate('()=>{window.__calls=[]}')
    d.locator('select[name=role]').select_option('Marketing xodimi')
    pg.wait_for_timeout(200)
    ck('«Marketing xodimi»ga qaytganda tavsif bo‘shaydi va yoziladigan bo‘ladi', d.locator('input[name=position]').input_value() == '' and d.locator('input[name=position]').evaluate('e=>e.readOnly') is False)
    ck('izoh yashiriladi', not d.locator('[data-mob-hint]').is_visible())
    d.locator('input[name=position]').fill('Grafik dizayner')
    d.locator('footer .primary').click()
    pg.wait_for_timeout(600)
    R = reg(pg); m2 = next(x for x in R['list'] if x['id'] == mid)
    ck('tahrir: lavozim «Grafik dizayner», rol o‘zgarmadi', m2['position'] == 'Grafik dizayner' and m2['role'] == 'Marketing xodimi', m2)
    calls = pg.evaluate('()=>window.__calls')
    ck('faqat lavozim o‘zgarsa ham bulutga yuboriladi', any(x['body'].get('position') == 'Grafik dizayner' for x in calls), calls)
    # qayta Mobilografga
    pg.evaluate('()=>{window.__calls=[]}')
    pg.locator(f'[data-st-edit="{mid}"]').first.click()
    pg.wait_for_timeout(300)
    d = dlg(pg)
    ck('Grafik dizayner tahririda select «Marketing xodimi»', d.locator('select[name=role]').input_value() == 'Marketing xodimi')
    d.locator('select[name=role]').select_option('Mobilograf')
    d.locator('footer .primary').click()
    pg.wait_for_timeout(600)
    R = reg(pg); m3 = next(x for x in R['list'] if x['id'] == mid)
    ck('qayta Mobilograf: lavozim «Mobilograf»', m3['position'] == 'Mobilograf' and m3['role'] == 'Marketing xodimi', m3)
    calls = pg.evaluate('()=>window.__calls')
    ck('qayta Mobilograf bulutga yuborildi', any(x['body'].get('position') == 'Mobilograf' for x in calls), calls)
    # --- oddiy marketing xodimi (erkin tavsif) buzilmagan
    pg.locator('#st-add').click(); pg.wait_for_timeout(300)
    d = dlg(pg)
    d.locator('select[name=role]').select_option('Marketing xodimi')
    ck('«Marketing xodimi» tanlanganda filial «Markaz», tavsif yoziladigan', d.locator('select[name=branch]').input_value() == 'Markaz' and d.locator('input[name=position]').evaluate('e=>e.readOnly') is False)
    d.locator('input[name=position]').fill('Brandface')
    fill_basic(pg, 'Test Brandface', '90 222 33 44')
    d.locator('footer .primary').click(); pg.wait_for_timeout(500)
    b = next((x for x in reg(pg)['list'] if x['name'] == 'Test Brandface'), None)
    ck('oddiy marketing xodimi: lavozim «Brandface»', bool(b) and b['position'] == 'Brandface' and b['role'] == 'Marketing xodimi', b)
    # --- o'qituvchi tanlanganda Mobilograf holati qolmaydi
    pg.locator('#st-add').click(); pg.wait_for_timeout(300)
    d = dlg(pg)
    d.locator('select[name=role]').select_option('Mobilograf'); pg.wait_for_timeout(100)
    d.locator('select[name=role]').select_option('O‘qituvchi'); pg.wait_for_timeout(100)
    ck('Mobilografdan o‘qituvchiga o‘tganda tavsif bo‘sh va yoziladigan', d.locator('input[name=position]').input_value() == '' and d.locator('input[name=position]').evaluate('e=>e.readOnly') is False)
    d.locator('[data-x]').first.click(); pg.wait_for_timeout(200)
    real = [e for e in errs if 'map is not a function' not in e]
    ck('JS xato yo‘q (director)', not real, real)
    ctx.close()


def run_manager(br):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed('FM-026')))
    pg.goto(f'http://127.0.0.1:{PORT}/manager.html')
    pg.wait_for_timeout(2500)
    print('--- manager')
    open_staff(pg, 'manager')
    pg.locator('#st-add').click(); pg.wait_for_timeout(300)
    o = opts(pg)
    ck('menejer: «Mobilograf» tanlovi ko‘rinmaydi', 'Mobilograf' not in o and 'Marketing xodimi' not in o, o)
    ck('menejer: o‘z rollari saqlangan', 'Supporter' in o and 'Administrator' in o, o)
    real = [e for e in errs if 'map is not a function' not in e]
    ck('JS xato yo‘q (manager)', not real, real)
    ctx.close()


with sync_playwright() as p:
    br = p.chromium.launch()
    try:
        run_director(br)
        run_manager(br)
    finally:
        br.close()
        srv.terminate()
print('\nNATIJA:', 'hammasi OK' if not fails else 'FAIL: ' + '; '.join(fails))
raise SystemExit(1 if fails else 0)
