"""Haqiqiy saytda (production) namuna (demo) ma'lumotlar ko'rinmasligi testi. Soxta Supabase, haqiqiy bazaga ulanmaydi.
Ishga tushirish:  python3 tests/staff/prod_demo_guard_test.py

2026-12-21 hodisasi: direktor paneli bulutga ulanmagan brauzerda ochilib, koddagi namuna xodimlar
(Kamol Ergashev, Miss Jansawle…) va «23 guruh, 412 o'quvchi» ko'ringan. Sabablar: bulut kirishi o'xshamasa
mahalliy (namuna) ro'yxat bilan kiritib yuborilgan; kirish oynasida «Namuna: telefon · PIN» yozilgan;
supabase-js tashqi CDN'dan yuklanmasa panel jim namuna rejimiga tushgan.
Sahifalar «newactionedu.test» manzilidan ochiladi (localhost emas => window.NA_PROD=true). Tekshiriladi:
 - supabase-js o'z saytimizdan (/vendor) yuklanadi, CDN kerak emas;
 - kirish oynasida namuna PIN va «PINni unutdingizmi» yo'q; bulut rad etsa mahalliy ro'yxat bilan kirilmaydi;
 - kutubxona yuklanmasa: kirish rad etiladi + xabar; ochiq sessiya bo'lsa «Panel bulutga ulanmagan» oynasi;
 - bulut sessiyasi bor, lekin ma'lumot yuklanmagan bo'lsa: «Ma'lumotlar bulutdan yuklanmadi» oynasi;
 - haqiqiy rejimda (yuklangan) oyna chiqmaydi.
director, manager, admin."""
import json, mimetypes, os, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOST = 'http://newactionedu.test'
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def serve(route):
    path = route.request.url[len(HOST):].split('?')[0] or '/'
    fp = os.path.join(REPO, path.lstrip('/'))
    if os.path.isdir(fp) or not os.path.exists(fp):
        return route.fulfill(status=404, body='nf')
    route.fulfill(status=200, body=open(fp, 'rb').read(), headers={'Content-Type': mimetypes.guess_type(fp)[0] or 'text/html'})


FAKE = r"""
(()=>{const fx=window.__fx={signIn:0,session:__SESS__};
 const ok=d=>Promise.resolve({data:d,error:null});
 const chain=()=>{const o=new Proxy(function(){}, {get:(t,p)=>{if(p==='then')return (a,b)=>ok([]).then(a,b);if(p==='maybeSingle'||p==='single')return ()=>ok(null);return ()=>o}});return o};
 const client={auth:{getSession:()=>ok({session:fx.session?{user:{id:'u1'},access_token:'t'}:null}),getUser:()=>ok({user:fx.session?{id:'u1'}:null}),
   signInWithPassword:()=>{fx.signIn++;return Promise.resolve({data:null,error:{message:'Invalid login credentials'}})},
   onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},
  from:()=>chain(),rpc:n=>n==='state_acl'?ok({all:true,rw:[],deny:[],prefix_rw:[]}):ok(null),
  functions:{invoke:()=>ok({})},channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}};
 window.supabase={createClient:()=>client};
})();
"""


def ctx_page(br, seed=None, fake=None, block_lib=False):
    ctx = br.new_context(viewport={'width': 1400, 'height': 900})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    req = []
    pg.on('request', lambda r: req.append(r.url))

    def router(route):
        u = route.request.url
        if u.startswith(HOST):
            if block_lib and '/vendor/' in u:
                return route.abort()
            return serve(route)
        return route.abort()
    pg.route('**/*', router)
    js = ''
    if seed:
        js += "(()=>{if(localStorage.getItem('__s'))return;const s=%s;for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));" \
              "if(s.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));localStorage.setItem('__s','1')})();" % json.dumps(seed)
    if fake is not None:
        js += FAKE.replace('__SESS__', 'true' if fake else 'false')
    if js:
        pg.add_init_script(js)
    return ctx, pg, errs, req


def guard_text(pg):
    return pg.evaluate("()=>{const g=document.getElementById('naSessGuard');return g?g.textContent:''}")


def blocked(pg, guard_word):
    """Foydalanuvchi panelni ko'rmaydi: ko'rinadigan himoya oynasi yoki kirish oynasi; namuna ism ko'rinmaydi."""
    gv = pg.is_visible('#naSessGuard') and guard_word in guard_text(pg)
    lv = pg.is_visible('#auth-phone')
    txt = pg.inner_text('body')
    demo = [n for n in ('Kamol Ergashev', 'Nodira Karimova', 'Miss Jansawle', 'Sunajon Turk tili') if n in txt]
    return (gv or lv) and not demo


def login_text(pg):
    return pg.evaluate("()=>{const o=document.querySelector('.auth-sub,.auth-msg');return Array.from(document.querySelectorAll('form p,.auth-msg,.auth-reset')).map(x=>x.textContent).join(' | ')}")


def in_panel(pg):
    return pg.evaluate("()=>document.documentElement.classList.contains('auth-ok')||document.body.classList.contains('auth-ok')||!!document.querySelector('.auth-ok')")


SID = {'director': 'D-001', 'manager': 'FM-026', 'admin': 'A-027'}
DEMO_LOGIN = {'director': ('901234567', '4826'), 'manager': ('905554433', '2026'), 'admin': ('906643377', '1357')}

with sync_playwright() as p:
    br = p.chromium.launch()
    for panel in ('director', 'manager', 'admin'):
        print('---', panel)
        url = f'{HOST}/{panel}.html'
        # 1) kutubxona o'z saytimizdan, CDN so'ralmaydi
        ctx, pg, errs, req = ctx_page(br)
        pg.goto(url); pg.wait_for_timeout(1500)
        ck(f'{panel}: NA_PROD true', pg.evaluate('()=>window.NA_PROD===true'))
        ck(f'{panel}: supabase /vendor dan yuklandi', pg.evaluate("()=>!!(window.supabase&&window.supabase.createClient)") and any('/vendor/supabase-2.45.4.js' in u for u in req))
        ck(f'{panel}: CDN so\'ralmadi', not any('jsdelivr' in u for u in req), [u for u in req if 'jsdelivr' in u])
        ck(f'{panel}: NACloud available', pg.evaluate('()=>NACloud.available()'))
        t = login_text(pg)
        ck(f'{panel}: kirishda namuna PIN yo\'q', 'Namuna' not in t and 'PIN' not in t.replace('PINni', ''), t)
        ck(f'{panel}: «PINni unutdingizmi» yo\'q', pg.query_selector('#auth-reset-open') is None)
        ck(f'{panel}: xato yo\'q', not errs, errs)
        ctx.close()
        # 2) bulut rad etadi — namuna PIN bilan mahalliy kirish yo'q
        ctx, pg, errs, req = ctx_page(br, fake=False)
        pg.goto(url); pg.wait_for_timeout(800)
        ph, pin = DEMO_LOGIN[panel]
        pg.fill('#auth-phone', ph); pg.fill('#auth-pin', pin); pg.click('.auth-submit'); pg.wait_for_timeout(800)
        msg = pg.evaluate("()=>document.querySelector('.auth-msg').textContent")
        ck(f'{panel}: namuna PIN bilan kirilmadi', not in_panel(pg) and pg.evaluate('()=>window.__fx.signIn') == 1, msg)
        ck(f'{panel}: «parol noto‘g‘ri» xabari', 'noto‘g‘ri' in msg, msg)
        ctx.close()
        # 3) kutubxona yuklanmadi — kirish rad etiladi
        ctx, pg, errs, req = ctx_page(br, block_lib=True)
        pg.goto(url); pg.wait_for_timeout(1000)
        ck(f'{panel}: kutubxonasiz NACloud yo\'q', not pg.evaluate('()=>NACloud.available()'))
        pg.fill('#auth-phone', ph); pg.fill('#auth-pin', pin); pg.click('.auth-submit'); pg.wait_for_timeout(600)
        msg = pg.evaluate("()=>document.querySelector('.auth-msg').textContent")
        ck(f'{panel}: kutubxonasiz kirilmadi', not in_panel(pg) and 'kutubxona yuklanmadi' in msg, msg)
        ctx.close()
        # 4) kutubxonasiz, eski ochiq sessiya, namuna rejim => «Panel bulutga ulanmagan»
        seed = {'newActionAuthSessionV1': {'staffId': SID[panel], 'v': 1, 'at': 1}}
        ctx, pg, errs, req = ctx_page(br, seed=seed, block_lib=True)
        pg.goto(url); pg.wait_for_timeout(2500)
        g = guard_text(pg)
        ck(f'{panel}: kutubxonasiz sessiya — panel ko‘rinmaydi (oyna yoki kirish)', blocked(pg, 'Panel bulutga ulanmagan'), g)
        ctx.close()
        # 5) bulut sessiyasi bor, lekin serverdan haqiqiy rejim kelmadi => «yuklanmadi» oynasi
        ctx, pg, errs, req = ctx_page(br, seed=seed, fake=True)
        pg.goto(url); pg.wait_for_timeout(3000)
        g = guard_text(pg)
        ck(f'{panel}: sessiya bor, ma\'lumot yo\'q — panel ko‘rinmaydi (oyna yoki kirish)', blocked(pg, 'bulutdan yuklanmadi'), g)
        if 'Qayta kirish' in g and pg.is_visible('#naSessGuard button'):
            pg.click('#naSessGuard button'); pg.wait_for_timeout(1500)
            ck(f'{panel}: «Qayta kirish» kirish oynasiga qaytaradi', pg.query_selector('#auth-phone') is not None and not guard_text(pg))
        ctx.close()
        # 6) haqiqiy rejim (bayroq bor) — oyna chiqmaydi
        seed2 = dict(seed, newActionDemoOffV1='1', newActionSyncReadyV1='u1')
        ctx, pg, errs, req = ctx_page(br, seed=seed2, fake=True)
        pg.goto(url); pg.wait_for_timeout(3000)
        ck(f'{panel}: haqiqiy rejimda oyna yo\'q', not guard_text(pg), guard_text(pg))
        ctx.close()
    br.close()

print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta xato: {fails}')
raise SystemExit(1 if fails else 0)
