"""«Yo'q» (absent) belgisi director/manager/admin guruh davomatida qizil; o'qituvchi oyligi «Yo'q» darslar uchun ham hisoblanadi
(o'qituvchi paneli «Oylik» va direktor oylik hisobi). Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/absent_red_pay_test.py"""
import json, os, subprocess, time, datetime, re
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8798
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TK = datetime.datetime(2027, 1, 15, 12, 0)  # joriy oylik 2027-yil yanvardan hisoblanadi (undan oldin 0), shuning uchun sana qat'iy
TODAY = TK.strftime('%Y-%m-%d')
FIRST = TODAY[:8] + '01'
D1 = (TK - datetime.timedelta(days=2)).strftime('%Y-%m-%d')
D2 = (TK - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br, pin):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili']}


def seed(sid):
    reg = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon', '9007'),
                    staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon', '9008'),
                    staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'),
                    staff('T-1', 'Test Ustoz', 'O‘qituvchi', '+998 90 706 24 21', '26-mikrorayon', '1110')], 'history': []}
    g = {'days': ALL, 'name': 'EN-1', 'room': '1-xona', 'time': '00:00', 'duration': 60, 'price': 480000, 'branch': '26-mikrorayon', 'course': 'Elementary',
         'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': 'Ingliz tili', 'startDate': FIRST, 'endDate': '2027-10-06',
         'module': '3-modul', 'part': 'a/b'}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33'}],
          'enrollments': [{'id': 'e1', 'group': 'EN-1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {D1: 'present', D2: 'absent'}}],
          'events': [], 'marketingShares': {}}
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh}
    if sid:
        s['newActionAuthSessionV1'] = {'staffId': sid, 'v': 1, 'at': 1}
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "if(seed.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def newpage(br, sd, url, w=1500):
    ctx = br.new_context(viewport={'width': w, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.clock.install(time=TODAY + 'T12:00:00+05:00')
    pg.add_init_script(init_js(sd))
    pg.goto(f'http://127.0.0.1:{PORT}/{url}')
    pg.wait_for_timeout(2500)
    return pg


def reddish(rgb):
    m = re.findall(r'\d+', rgb or '')
    if len(m) < 3:
        return False
    r, g, b = map(int, m[:3])
    return r > 180 and g < 90 and b < 110


if D1[:7] != TODAY[:7]:
    print('SKIP (oyning 1–2-kuni)'); srv.terminate(); raise SystemExit(0)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = newpage(br, seed(sid), panel + '.html')
            pg.evaluate("()=>{document.dispatchEvent(new CustomEvent('director:group-open',{detail:{name:'EN-1',course:'Elementary'}}));showDirectorView('groupProfile')}")
            pg.wait_for_timeout(900)
            pg.locator('[data-tab="attendance"]').first.click(); pg.wait_for_timeout(700)
            bg = pg.evaluate("()=>{const b=document.querySelector('.gp-mark.absent');return b?getComputedStyle(b).backgroundColor:null}")
            ck(f'{panel}: «Yo‘q» qizil', reddish(bg), bg)
            ck(f'{panel}: JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
        # o'qituvchi paneli: oylik «Yo'q» dars uchun ham (2 dars × 40% × 40 000 = 32 000)
        pg = newpage(br, seed(None), 'teacher.html', 390)
        if pg.locator('input[name=phone]').first.is_visible():
            pg.fill('input[name=phone]', '90 706 24 21'); pg.fill('input[name=pin]', '1110')
            pg.locator('button:visible:has-text("Kirish")').first.click(); pg.wait_for_timeout(2500)
        pg.locator('button[data-view=salary]').first.click(); pg.wait_for_timeout(800)
        txt = pg.locator('#sp-view').inner_text().replace('\u00a0', ' ')
        ck('O‘qituvchi oyligi: «Yo‘q» dars ham hisoblandi (32 000)', '32 000' in txt and '16 000' not in txt.split('32 000')[0][-30:], txt[:600])
        ck('O‘qituvchi: JS xato yo‘q', not pg.errs, pg.errs)
        pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
