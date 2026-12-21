"""3-bosqich: marketing, supporter va o'qituvchi panellarida namuna ma'lumot qolmaganini tekshiradi. Soxta ma'lumot.
Ishga tushirish:  python3 tests/staff/demo_panels_test.py
 - marketing.html: sarlavhada kirgan xodimning ismi (namuna «Aziza Xudoyberdiyeva» emas), marketing xarajati yo'q bo'lsa
   soxta summalar chiqmaydi, barcha bo'limlar xatosiz ochiladi;
 - supporter.html / teacher.html: kirgan xodim uchun namuna topshiriq, namuna davomat («Namunaviy»), namuna xodim ismlari yo'q."""
import json, os, re, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8798
BASE = f'http://127.0.0.1:{PORT}'
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
DEMO = ['Aziza Xudoyberdiyeva', 'Nodira Karimova', 'Kamol Ergashev', 'Umida Admin', 'Manzura Utegenova', 'Madina Bekmuratova',
        'Gulzira Mambetova', 'Hoshim Karimov', 'Speaking Club', 'Dars kuzatuvi jadvalini yangilash', 'Sinf xonalari tayyorligini', 'Namunaviy']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def page(br, seed, sess):
    ctx = br.new_context(viewport={'width': 1300, 'height': 900})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
    pg.add_init_script("(()=>{if(localStorage.getItem('__s'))return;const s=%s,ss=%s;for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));for(const k in ss)sessionStorage.setItem(k,ss[k]);localStorage.setItem('__s','1')})();" % (json.dumps(seed), json.dumps(sess)))
    pg.clock.install(time='2026-12-21T10:00:00+05:00')
    return ctx, pg, errs


REG = {'list': [
    {'id': 'S1', 'name': 'Test Supporter', 'role': 'Supporter', 'position': 'Supporter', 'phone': '+998 91 000 00 21', 'branch': '26-mikrorayon', 'pin': None, 'status': 'Faol', 'v': 1},
    {'id': 'T1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 91 000 00 22', 'branch': '26-mikrorayon', 'pin': None, 'status': 'Faol', 'v': 1}],
    'history': []}

with sync_playwright() as p:
    br = p.chromium.launch()
    for real in (True, False):
        mode = 'haqiqiy' if real else "bo'sh"
        seed = {'newActionCloudUserV1': {'name': 'Test Marketing', 'role': 'marketing'},
                'newActionDirectorLeadsDemoV1': {'leads': []}}
        if real:
            seed['newActionDemoOffV1'] = '1'
        ctx, pg, errs = page(br, seed, {'naMarketingManagerDemoSession': '1'})
        pg.goto(f'{BASE}/marketing.html'); pg.wait_for_timeout(2000)
        txt = pg.inner_text('body')
        names = pg.evaluate("()=>[...document.querySelectorAll('[data-mm-name]')].map(x=>x.textContent)")
        ck(f'marketing ({mode}): sarlavhada kirgan xodim ismi', names and all(n == 'Test Marketing' for n in names) and 'Salom, Test' in txt and 'Aziza' not in txt, (names, txt[:120]))
        views = pg.evaluate("()=>[...new Set([...document.querySelectorAll('[data-view]')].map(b=>b.dataset.view))]")
        found = set()
        for v in views:
            try:
                pg.evaluate("v=>{const b=document.querySelector(`.nav-item[data-view=\"${v}\"],[data-view=\"${v}\"]`);b&&b.click()}", v)
                pg.wait_for_timeout(300)
                t = pg.inner_text('body')
                found |= {n for n in DEMO if n in t}
                if re.search(r'2[\s\u00a0]?400[\s\u00a0]?000|1[\s\u00a0]?500[\s\u00a0]?000', t):
                    found.add(f'{v}: soxta xarajat summasi')
            except Exception as e:
                errs.append(f'{v}: {e}')
        ck(f'marketing ({mode}): {len(views)} bo\'lim — namuna yo\'q', not found, sorted(found))
        ck(f'marketing ({mode}): JS xato yo\'q', not errs, errs[:4])
        ctx.close()

        for panel, sid, skey in (('supporter', 'S1', 'naSupporterSession'), ('teacher', 'T1', 'naTeacherSession')):
            seed = {'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': []}}
            if real:
                seed['newActionDemoOffV1'] = '1'
            ctx, pg, errs = page(br, seed, {skey: sid})
            pg.goto(f'{BASE}/{panel}.html'); pg.wait_for_timeout(2000)
            found = set()
            views = pg.evaluate("()=>[...new Set([...document.querySelectorAll('.mobile-nav [data-view],nav [data-view]')].map(b=>b.dataset.view))]")
            for v in [None] + views:
                if v:
                    try:
                        pg.evaluate("v=>{const b=document.querySelector(`.mobile-nav [data-view=\"${v}\"],nav [data-view=\"${v}\"]`);b&&b.click()}", v)
                        pg.wait_for_timeout(300)
                    except Exception as e:
                        errs.append(str(e)[:100])
                found |= {n for n in DEMO if n in pg.inner_text('body')}
            st = pg.evaluate("()=>{try{return (JSON.parse(localStorage.getItem('newActionTasksV2')||'{}').tasks||[]).length}catch(e){return -1}}")
            att = pg.evaluate("()=>{try{return Object.values(JSON.parse(localStorage.getItem('newActionAttendanceV2')||'{}').records||{}).filter(r=>r&&r.source==='Namunaviy').length}catch(e){return -1}}")
            ck(f'{panel} ({mode}): {len(views)} bo\'lim — namuna ism/topshiriq yo\'q', not found, sorted(found))
            ck(f'{panel} ({mode}): namuna topshiriq va davomat yozilmadi', st in (0, -1) and att in (0, -1), (st, att))
            ck(f'{panel} ({mode}): JS xato yo\'q', not errs, errs[:4])
            ctx.close()
    br.close()
srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta xato: {fails}')
raise SystemExit(1 if fails else 0)
