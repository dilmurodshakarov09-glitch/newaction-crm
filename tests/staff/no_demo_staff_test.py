"""1-bosqich: namuna (demo) xodimlar koddan olib tashlangani testi. Soxta ma'lumot, haqiqiy bazaga ulanmaydi.
Ishga tushirish:  python3 tests/staff/no_demo_staff_test.py

Tekshiriladi:
 - director/manager/admin: bo'sh brauzerda xodimlar reestri bo'sh (namuna xodim yozilmaydi), kirish oynasida
   «Namuna: … PIN» yo'q, namuna PIN bilan (4826/2026/1357) kirib bo'lmaydi;
 - «O'qituvchilar» va «Xodimlar» sahifalarida namuna ismlar yo'q (haqiqiy rejimda — faqat reestrdagilar);
 - teacher/supporter: kirish sahifasida «Namuna kirish» bloki yo'q, namuna PIN (1010/1470) bilan kirib bo'lmaydi;
   haqiqiy saytda (NA_PROD) bulut rad etsa mahalliy ro'yxat bilan kirilmaydi."""
import json, mimetypes, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8791
LOC = f'http://127.0.0.1:{PORT}'
PROD = 'http://newactionedu.test'
DEMO = ['Nodira Karimova', 'Kamol Ergashev', 'Aziza Xudoyberdiyeva', 'Shaxnoza Aliyeva', 'Dilnoza Xasanova', 'Gulayim Jumabayeva',
        'Sunajon Turk tili', 'Zarina Qodirova', 'Svetlana Ivanova', 'Elif Yilmaz', 'Manzura Utegenova', 'Malika Usmonova',
        'Umida Admin', 'Shahlo Karimova', 'Gulzira Mambetova', 'Jasur Tursunov', 'Madina Allabergenova']
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def serve_prod(route):
    u = route.request.url
    if not u.startswith(PROD):
        return route.abort()
    fp = os.path.join(REPO, u[len(PROD):].split('?')[0].lstrip('/'))
    if not os.path.isfile(fp):
        return route.fulfill(status=404, body='nf')
    route.fulfill(status=200, body=open(fp, 'rb').read(), headers={'Content-Type': mimetypes.guess_type(fp)[0] or 'text/html'})


FAKE_FAIL = r"""(()=>{window.__fx={signIn:0};const ok=d=>Promise.resolve({data:d,error:null});
 const chain=()=>{const o=new Proxy(function(){}, {get:(t,p)=>{if(p==='then')return (a,b)=>ok([]).then(a,b);if(p==='maybeSingle'||p==='single')return ()=>ok(null);return ()=>o}});return o};
 const c={auth:{getSession:()=>ok({session:null}),getUser:()=>ok({user:null}),signInWithPassword:()=>{__fx.signIn++;return Promise.resolve({data:null,error:{message:'Invalid login credentials'}})},
  onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},from:()=>chain(),rpc:()=>ok(null),functions:{invoke:()=>ok({})},
  channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}};window.supabase={createClient:()=>c}})();"""


def page(br, prod=False, init=''):
    ctx = br.new_context(viewport={'width': 1400, 'height': 900})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    if prod:
        pg.route('**/*', serve_prod)
    else:
        pg.route(lambda u: not u.startswith(LOC), lambda r: r.abort())
    if init:
        pg.add_init_script(init)
    return ctx, pg, errs


def demo_in(text):
    return [n for n in DEMO if n in text]


REG = {'list': [
    {'id': 'D-001', 'name': 'Test Direktor', 'role': 'Direktor', 'position': 'Direktor', 'phone': '+998 90 000 00 03', 'branch': 'Markaz', 'pin': None, 'status': 'Faol', 'v': 1},
    {'id': 'T-1', 'name': 'Miss Haqiqiy', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 000 00 11', 'branch': '26-mikrorayon', 'pin': None, 'status': 'Faol', 'v': 1}],
    'history': []}

with sync_playwright() as p:
    br = p.chromium.launch()
    for panel, (ph, pin) in {'director': ('901234567', '4826'), 'manager': ('905554433', '2026'), 'admin': ('906643377', '1357')}.items():
        print('---', panel)
        # 1) bo'sh brauzer, localhost (bulutsiz)
        ctx, pg, errs = page(br)
        pg.goto(f'{LOC}/{panel}.html'); pg.wait_for_timeout(1200)
        reg = pg.evaluate("()=>NewActionStaff.read().list.length")
        ck(f'{panel}: bo\'sh brauzerda reestr bo\'sh', reg == 0, reg)
        stored = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionStaffRegistryV1')||'{\"list\":[]}').list.length")
        ck(f'{panel}: reestr localStorage\'ga namuna yozmadi', stored == 0, stored)
        ck(f'{panel}: kirish oynasida namuna PIN yo\'q', 'Namuna:' not in pg.inner_text('body'))
        pg.fill('#auth-phone', ph); pg.fill('#auth-pin', pin); pg.click('.auth-submit'); pg.wait_for_timeout(500)
        ck(f'{panel}: namuna PIN bilan kirilmadi', pg.query_selector('#auth-phone') is not None and 'noto‘g‘ri' in pg.inner_text('.auth-msg'), pg.inner_text('.auth-msg'))
        ck(f'{panel}: xato yo\'q', not errs, errs)
        ctx.close()
        # 2) haqiqiy rejim: O'qituvchilar / Xodimlar sahifalarida faqat reestrdagilar
        seed = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG,
                'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': []}}
        sid = {'director': 'D-001', 'manager': 'D-001', 'admin': 'D-001'}[panel]
        init = ("(()=>{const s=%s;for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));"
                "const a=JSON.stringify({staffId:'%s',v:1,at:1});localStorage.setItem('newActionAuthSessionV1',a);sessionStorage.setItem('newActionAuthSessionV1',a)})();") % (json.dumps(seed), sid)
        ctx, pg, errs = page(br, init=init)
        pg.goto(f'{LOC}/{panel}.html'); pg.wait_for_timeout(1500)
        found = []
        for v in ('teachers', 'staff'):
            pg.evaluate("v=>{location.hash='#'+v;const a=document.querySelector(`[data-view=\"${v}\"]`);a&&a.click()}", v)
            pg.wait_for_timeout(700)
            found += demo_in(pg.inner_text('body'))
        ck(f'{panel}: O‘qituvchilar/Xodimlar sahifalarida namuna ism yo‘q', not found, sorted(set(found)))
        ck(f'{panel}: xato yo\'q (haqiqiy rejim)', not errs, errs)
        ctx.close()

    for panel, (ph, pin) in {'teacher': ('90 100 20 30', '1010'), 'supporter': ('91 273 84 84', '1470')}.items():
        print('---', panel)
        ctx, pg, errs = page(br)
        pg.goto(f'{LOC}/{panel}.html'); pg.wait_for_timeout(1200)
        html = pg.content()
        ck(f'{panel}: «Namuna kirish» bloki yo\'q', 'Namuna kirish' not in html and not demo_in(pg.inner_text('body')))
        pg.fill('#sp-login [name=phone]', ph); pg.fill('#sp-login [name=pin]', pin); pg.click('#sp-login [type=submit]'); pg.wait_for_timeout(600)
        ck(f'{panel}: namuna PIN bilan kirilmadi (localhost)', pg.evaluate("()=>document.getElementById('app-root').hidden"))
        ck(f'{panel}: xato yo\'q', not errs, errs)
        ctx.close()
        # haqiqiy sayt: bulut rad etadi
        ctx, pg, errs = page(br, prod=True, init=FAKE_FAIL)
        pg.goto(f'{PROD}/{panel}.html'); pg.wait_for_timeout(1200)
        pg.evaluate("r=>localStorage.setItem('newActionStaffRegistryV1',JSON.stringify(r))",
                    {'list': [{'id': 'X1', 'name': 'Mahalliy Odam', 'role': 'O‘qituvchi' if panel == 'teacher' else 'Supporter', 'phone': '+998 ' + ph, 'branch': '26-mikrorayon', 'pin': pin, 'status': 'Faol'}], 'history': []})
        pg.fill('#sp-login [name=phone]', ph); pg.fill('#sp-login [name=pin]', pin); pg.click('#sp-login [type=submit]'); pg.wait_for_timeout(800)
        ck(f'{panel}: production — bulut rad etsa mahalliy ro\'yxat bilan kirilmadi',
           pg.evaluate("()=>document.getElementById('app-root').hidden") and pg.evaluate('()=>__fx.signIn') == 1,
           pg.inner_text('#sp-err'))
        ctx.close()
    br.close()
srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta xato: {fails}')
raise SystemExit(1 if fails else 0)
