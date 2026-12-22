"""Namuna (demo) ma'lumot qoldiqlarini topuvchi «aylanib chiqish» testi. Soxta ma'lumot, haqiqiy bazaga ulanmaydi.
Ishga tushirish:  python3 tests/staff/demo_crawl_test.py            (hamma bosqich belgilari)
                  STAGE=2 python3 tests/staff/demo_crawl_test.py    (faqat 1–2-bosqich belgilari)

director/manager/admin panellarining har bir menyu bo'limini (va ichki tablarini) ochadi:
 - sahifada JS xato bo'lmasligi kerak (haqiqiy rejimda ham, bo'sh/namuna rejimida ham);
 - sahifa matnida namuna xodim/guruh/o'quvchi belgilari bo'lmasligi kerak (bosqichga qarab).
Haqiqiy rejim: newActionDemoOffV1=1, reestrda 3 ta soxta xodim, guruh/o'quvchi yo'q.
Bo'sh rejim: localStorage bo'sh (bulutsiz localhost) — eski «namuna rejimi» shu holatda ishlardi."""
import json, os, re, subprocess, sys, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8793
BASE = f'http://127.0.0.1:{PORT}'
STAGE = int(os.environ.get('STAGE', '3'))
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:900]))
    if not cond:
        fails.append(name)


STAFF = ['Nodira Karimova', 'Kamol Ergashev', 'Aziza Xudoyberdiyeva', 'Shaxnoza Aliyeva', 'Dilnoza Xasanova',
         'Gulayim Jumabayeva', 'Sunajon Turk tili', 'Zarina Qodirova', 'Svetlana Ivanova', 'Elif Yilmaz',
         'Manzura Utegenova', 'Malika Usmonova', 'Umida Admin', 'Shahlo Karimova', 'Gulzira Mambetova']
STUDENTS = ['Hoshim Karimov', 'Saida Samandarova', 'Madina Rahimova', 'Azamat Bekmuratov', 'Eshpanova Ayman',
            'Azamatova Madina', 'Allabergenov Sardor', 'Bekzod Rahmonov', 'Jasur Toshpulatov', 'Kamila Jumanazarova']
GROUPS = re.compile(r'\b(A123|A208|A315|B105|B121|B208|KIDS1|KIDS2|RUS1|TUR1)\b')

REG = {'list': [
    {'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'position': 'Direktor', 'phone': '+998 90 000 00 03', 'branch': 'Markaz', 'pin': None, 'status': 'Faol', 'v': 1},
    {'id': 'M-1', 'name': 'Test Menejer', 'role': 'Filial menejeri', 'position': 'Filial menejeri', 'phone': '+998 90 000 00 01', 'branch': '26-mikrorayon', 'pin': None, 'status': 'Faol', 'v': 1},
    {'id': 'A-1', 'name': 'Test Admin', 'role': 'Administrator', 'position': 'Administrator', 'phone': '+998 90 000 00 02', 'branch': '26-mikrorayon', 'pin': None, 'status': 'Faol', 'v': 1}],
    'history': []}
SID = {'director': 'D-001', 'manager': 'M-1', 'admin': 'A-1'}
CROLE = {'director': 'super_admin', 'manager': 'manager', 'admin': 'admin'}


def init_js(panel, real):
    seed = {'newActionStaffRegistryV1': REG, 'newActionCloudUserV1': {'name': 'T', 'role': CROLE[panel]}}
    if real:
        seed.update({'newActionDemoOffV1': '1', 'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': []}})
    return ("(()=>{if(localStorage.getItem('__s'))return;const s=%s;for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));"
            "const a=JSON.stringify({staffId:'%s',v:1,at:1});localStorage.setItem('newActionAuthSessionV1',a);sessionStorage.setItem('newActionAuthSessionV1',a);localStorage.setItem('__s','1')})();") % (json.dumps(seed), SID[panel])


def markers(text):
    out = []
    if STAGE >= 1:
        out += [n for n in STAFF if n in text]
    if STAGE >= 2:
        out += [n for n in STUDENTS if n in text]
        out += sorted(set(GROUPS.findall(text)))
    return out


def crawl(br, panel, real):
    ctx = br.new_context(viewport={'width': 1440, 'height': 900})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
    pg.add_init_script(init_js(panel, real))
    pg.clock.install(time='2026-12-21T10:00:00+05:00')
    pg.goto(f'{BASE}/{panel}.html')
    pg.wait_for_timeout(2500)
    views = pg.evaluate("()=>[...new Set([...document.querySelectorAll('nav [data-view],nav [data-manager-view]')].map(a=>a.dataset.view||a.dataset.managerView))]")
    found = {}
    for v in views:
        try:
            pg.evaluate("v=>{const a=document.querySelector(`nav [data-view=\"${v}\"],nav [data-manager-view=\"${v}\"]`);a&&a.click()}", v)
            pg.wait_for_timeout(500)
            sec = pg.query_selector(f'#view-{v}') or pg.query_selector(f'#manager-view-{v}') or pg.query_selector(f'[data-manager-section="{v}"]')
            tabs = sec.query_selector_all('[role=tab],[data-tab],.tab,.tabs button') if sec else []
            texts = [pg.inner_text('main') if pg.query_selector('main') else pg.inner_text('body')]
            for t in tabs[:12]:
                try:
                    if t.is_visible():
                        t.click(timeout=800); pg.wait_for_timeout(250)
                        texts.append(pg.inner_text('main') if pg.query_selector('main') else pg.inner_text('body'))
                except Exception:
                    pass
            m = sorted(set(sum((markers(x) for x in texts), [])))
            if m:
                found[v] = m
        except Exception as e:
            errs.append(f'{v}: {str(e)[:150]}')
    mode = 'haqiqiy' if real else "bo'sh"
    ck(f'{panel} ({mode}): {len(views)} bo\'lim — JS xato yo\'q', not errs, errs[:6])
    ck(f'{panel} ({mode}): namuna belgilari yo\'q', not found, found)
    ctx.close()


with sync_playwright() as p:
    br = p.chromium.launch()
    for panel in sys.argv[1:] or ['director', 'manager', 'admin']:
        for real in (True, False):
            crawl(br, panel, real)
    br.close()
srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta xato: {fails}')
raise SystemExit(1 if fails else 0)
