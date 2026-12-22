"""Filial menejeri paneli: «Marketing» bo'limi faqat 21-mikrorayon menejeriga (soxta ma'lumot, haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/marketing/manager_marketing_test.py

Dilmurod (2026-12-21): «Marketing bo'limini faqat 21-mikrorayon filial menejeri paneliga ham chiqarib ber. Director dagi barcha
vakolatlarni ber». Tekshiriladi:
 - manager.html dagi marketing kodi director.html bilan bir xil (tools/gen_marketing_manager.py --check);
 - 21-mikrorayon menejeri: menyuda «Marketing» (Sozlamalardan oldin), bo'lim ochiladi, hamma tablar (umumiy, kontent reja,
   «Videolar va AI skript», video kutubxona), kontent rejada videoni qabul qilish va joylash ishlaydi, tarixda «Menejer»;
 - 26-mikrorayon menejeri, admin, nofaol yoki boshqa lavozimdagi xodim: marketing kodi umuman ishga tushmaydi."""
import json, os, subprocess, sys, time
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8797
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


r = subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'gen_marketing_manager.py'), '--check'], capture_output=True, text=True)
ck('manager.html marketing nusxasi director.html bilan bir xil (generator --check)', r.returncode == 0, r.stdout + r.stderr)

srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)


def st(i, name, role, br, ph, status='Faol', pos=None):
    return {'id': i, 'name': name, 'role': role, 'position': pos or role, 'phone': ph, 'branch': br, 'pin': '900900', 'status': status, 'v': 1}


REG = {'list': [st('FM-021', 'Test Jon', 'Filial menejeri', '21-mikrorayon', '+998 90 000 00 21'),
                st('FM-026', 'Test Gulnur', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 26'),
                st('FM-OLD', 'Eski Menejer', 'Filial menejeri', '21-mikrorayon', '+998 90 000 00 22', status='Nofaol'),
                st('A-021', 'Test Admin', 'Administrator', '21-mikrorayon', '+998 90 000 00 23'),
                st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03'),
                st('MOB-1', 'Test Mobilograf', 'Marketing xodimi', 'Markaz', '+998 90 000 00 09', pos='Mobilograf')], 'history': []}


def plan():
    T = date.today()
    M = T - timedelta(days=T.weekday())

    def it(i, status):
        x = {'id': i, 'weekId': 'w1', 'kind': 'reels', 'n': 1, 'title': 'Video ' + i, 'course': 'IELTS', 'branch': 'Markaz', 'platform': 'Instagram',
             'hook': 'Hook', 'scenes': [{'shot': 'a', 'say': 'b', 'onscreen': 'c'}], 'caption': 'Caption ' + i, 'hashtags': ['#na'], 'cta': 'Yozing',
             'durationSec': 30, 'dueDate': (M - timedelta(days=4)).isoformat(), 'publishDate': (M + timedelta(days=1)).isoformat(),
             'status': status, 'who': 'MOB-1', 'drive': 'https://drive.google.com/file/d/' + i, 'returnNote': '', 'log': []}
        return x
    w = {'id': 'w1', 'weekStart': M.isoformat(), 'status': 'Tasdiqlandi', 'order': {'posts': 0, 'reels': 1}, 'createdAt': M.isoformat() + 'T00:00:00Z'}
    return {'v': 1, 'weeks': [w], 'items': [it('r1', 'Tekshiruvda')]}


def seed(sid, cloud=None):
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG,
         'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
         'newActionDirectorLeadsDemoV1': {'leads': [], 'deleted': [], 'sources': [], 'srcHidden': [], 'locks': {}, 'mkDemo': 1},
         'newActionVideoLibV1': {'list': []}, 'newActionContentPlanV1': plan(),
         'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}
    if cloud:
        s['newActionCloudUserV1'] = cloud
    return s


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def open_page(br, panel, sid, cloud=None, wait=2500):
    ctx = br.new_context(viewport={'width': 1400, 'height': 950})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid, cloud)))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(wait)
    return ctx, pg, errs


STATE = """()=>({link:!!document.querySelector('nav a[data-view=marketing]'),view:!!document.querySelector('#view-marketing'),
 cp:typeof window.NAContentPlanUI,ed:typeof window.NAVideosEditor,ai:typeof window.NAMktAI,
 injected:document.querySelectorAll('script#na-content-plan').length})"""


def no_marketing(br, panel, sid, label, cloud=None):
    ctx, pg, errs = open_page(br, panel, sid, cloud, wait=4000)
    s = pg.evaluate(STATE)
    ck(f'{label}: menyuda «Marketing» yo‘q, bo‘lim va marketing kodi ishga tushmagan',
       not s['link'] and not s['view'] and s['cp'] == 'undefined' and s['ed'] == 'undefined' and s['ai'] == 'undefined' and s['injected'] == 0, s)
    ck(f'{label}: JS xato yo‘q', not errs, errs)
    ctx.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        print('--- 21-mikrorayon menejeri')
        ctx, pg, errs = open_page(br, 'manager', 'FM-021', {'name': 'Test Jon', 'role': 'manager', 'phone': '+998900000021', 'at': 1})
        s = pg.evaluate(STATE)
        ck('21 menejer: marketing kodi ishga tushdi (Marketing, kontent reja, video kutubxona, AI skript)',
           s['link'] and s['view'] and s['cp'] == 'object' and s['ed'] != 'undefined' and s['ai'] == 'object' and s['injected'] == 1, s)
        order = pg.evaluate("()=>[...document.querySelectorAll('nav > a')].map(a=>a.dataset.view||a.dataset.managerView)")
        ck('21 menejer: menyuda «Marketing» «Sozlamalar»dan oldin', 'marketing' in order and 'settings' in order and order.index('marketing') < order.index('settings'), order)
        pg.evaluate("()=>document.querySelector('nav a[data-view=marketing]').click()")
        pg.wait_for_timeout(600)
        act = pg.evaluate("()=>({view:document.querySelector('#view-marketing').classList.contains('active'),nav:document.querySelector('nav a[data-view=marketing]').classList.contains('active'),others:[...document.querySelectorAll('.view-section.active')].map(v=>v.id)})")
        ck('21 menejer: «Marketing» bosilganda bo‘lim ochiladi (menyu tugmasi faol)', act['view'] and act['nav'] and act['others'] == ['view-marketing'], act)
        tabs = pg.evaluate("()=>[...document.querySelectorAll('#view-marketing [data-marketing-tab]')].map(b=>b.dataset.marketingTab)")
        ck('21 menejer: direktordagi barcha tablar bor (umumiy, kontent reja...)', 'overview' in tabs and 'plan' in tabs, tabs)
        ck('21 menejer: «🎬 Videolar va AI skript» tugmasi bor', pg.locator('#view-marketing .nav-open-mk').count() >= 1)
        # har bir tabni ochib ko'rish
        bad = []
        for t in tabs:
            pg.evaluate("t=>document.querySelector(`#view-marketing [data-marketing-tab='${t}']`).click()", t)
            pg.wait_for_timeout(350)
            if not pg.evaluate("()=>document.querySelector('#view-marketing').textContent.trim().length>50"):
                bad.append(t)
        ck('21 menejer: har bir tab ochiladi', not bad, bad)
        # «Videolar va AI skript» oynasi
        pg.evaluate("()=>document.querySelector('#view-marketing .nav-open-mk').click()")
        pg.wait_for_timeout(500)
        ck('21 menejer: «Videolar va AI skript» oynasi ochiladi', pg.locator('dialog[open]').count() >= 1)
        pg.evaluate("()=>document.querySelectorAll('dialog[open]').forEach(d=>d.close())")
        # kontent reja: qabul qilish va joylash
        pg.evaluate("()=>document.querySelector('[data-marketing-tab=plan]').click()")
        pg.wait_for_timeout(600)
        ck('21 menejer: kontent rejada hafta ko‘rinadi', pg.locator('.cp-week').count() >= 1)
        pg.click('[data-cp-accept=r1]')
        pg.wait_for_timeout(400)
        it = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionContentPlanV1')).items[0]")
        ck('21 menejer: videoni qabul qila oladi, tarixda «Menejer qabul qildi»', it['status'] == 'Qabul qilindi' and any(l.get('text') == 'Menejer qabul qildi' and l.get('by') == 'Test Jon' for l in it.get('log', [])), it)
        pg.click('.cp-card[data-cp-open=r1]')
        pg.wait_for_timeout(300)
        pg.click('dialog[open] [data-cp-post]')
        pg.wait_for_timeout(300)
        pg.click('dialog[open] [data-y]')
        pg.wait_for_timeout(500)
        it = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionContentPlanV1')).items[0]")
        lib = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionVideoLibV1')).list")
        ck('21 menejer: videoni joylay oladi (tarixda «menejer belgiladi»), video kutubxonaga tushadi',
           it['status'] == 'Joylandi' and it.get('postedBy') == 'Test Jon' and any('menejer belgiladi' in (l.get('text') or '') for l in it.get('log', []))
           and any(x.get('contentItemId') == 'r1' for x in lib), {'item': it, 'lib': lib})
        # #marketing manzili bilan ochilganda bo'lim o'zi ochiladi
        pg.goto(f'http://127.0.0.1:{PORT}/manager.html#marketing')
        pg.reload()
        pg.wait_for_timeout(2500)
        ck('21 menejer: manager.html#marketing → Marketing bo‘limi ochiq', pg.evaluate("()=>document.querySelector('#view-marketing')?.classList.contains('active')") is True)
        ck('21 menejer: JS xato yo‘q', not errs, errs)
        ctx.close()

        print('--- boshqalar')
        no_marketing(br, 'manager', 'FM-026', '26 menejer', {'name': 'Test Gulnur', 'role': 'manager', 'phone': '+998900000026', 'at': 1})
        no_marketing(br, 'manager', 'FM-OLD', 'nofaol 21 menejer')
        no_marketing(br, 'manager', 'FM-021', '21 menejer, lekin bulut roli admin', {'name': 'Test Jon', 'role': 'branch_admin', 'phone': '+998900000021', 'at': 1})
        no_marketing(br, 'admin', 'A-021', '21 admin (admin.html)')
        no_marketing(br, 'manager', 'NOPE', 'sessiya xodimi reestrda yo‘q')

        print('--- direktor (o‘zgarmagan)')
        ctx, pg, errs = open_page(br, 'director', 'D-001')
        s = pg.evaluate(STATE)
        ck('direktor: Marketing va kontent reja avvalgidek', s['link'] and s['view'] and s['cp'] == 'object' and s['injected'] == 1, s)
        ck('direktor: JS xato yo‘q', not errs, errs)
        ctx.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
