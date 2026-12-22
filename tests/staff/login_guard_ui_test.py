"""Kirish urinishlari cheklovi — 8 ta sahifa (2026-12-22). Soxta Supabase, haqiqiy bazaga ulanmaydi.
Ishga tushirish:  python3 tests/staff/login_guard_ui_test.py

Sahifa avval login_start(telefon, parol) ni so'raydi (SQL: tools/sql/2026-12-login-guard.sql, bazaviy test:
tests/db/login_guard_test.sh), so'ng u bergan kalit bilan kiradi. Tekshiriladi:
 - kalit kelsa kirish kalit bilan (PIN emas), kalit bo'lmasa (1-bosqich) PIN bilan;
 - xato parol: to'g'ridan-to'g'ri kirish urinilmaydi, «noto‘g‘ri» deyiladi;
 - qulf: necha daqiqa kutish yoziladi, o'quvchida hisob ochish (student-activate) ham chaqirilmaydi;
 - login_start ishlamasa — «parol noto‘g‘ri» emas, aloqa haqida xabar; funksiya yo'q bo'lsa (rollback) — eskicha;
 - marketing sahifasida production'da namuna PIN ishlamaydi."""
import json, mimetypes, os
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOST = 'http://newactionedu.test'
LOCK = 'Juda ko‘p xato urinish. 15 daqiqadan keyin qayta urinib ko‘ring yoki administratordan yangi parol so‘rang.'
STAFF = ('#auth-phone', '#auth-pin', '.auth-msg')
PAGES = {'director': STAFF, 'manager': STAFF, 'admin': STAFF,
         'teacher': ('#sp-login [name=phone]', '#sp-login [name=pin]', '#sp-err'),
         'supporter': ('#sp-login [name=phone]', '#sp-login [name=pin]', '#sp-err'),
         'marketing': ('#mm-login-form [name=phone]', '#mm-login-form [name=pin]', '#mm-login-error'),
         'student': ('#fin [name=phone]', '#fin [name=pass]', '#er'),
         'mobilograf': ('#mb-phone', '#mb-pass', '#mb-login-err')}
fails = []; n = [0]


def ck(name, cond, extra=''):
    n[0] += 1
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:400]))
    if not cond:
        fails.append(name)


FAKE = r"""
(()=>{const fx=window.__fx={rpc:[],pw:[],fn:[]},S=__S__;
 const ok=d=>Promise.resolve({data:d,error:null}),no=(m,c)=>Promise.resolve({data:null,error:{message:m,code:c}});
 const chain=()=>{const o=new Proxy(function(){}, {get:(t,p)=>{if(p==='then')return (a,b)=>ok([]).then(a,b);if(p==='maybeSingle'||p==='single')return ()=>ok(null);return ()=>o}});return o};
 const client={auth:{getSession:()=>ok({session:null}),getUser:()=>ok({user:null}),
   signInWithPassword:c=>{fx.pw.push(c);return no('Invalid login credentials')},
   onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},
  from:()=>chain(),rpc:(name,a)=>{if(name!=='login_start')return ok(null);fx.rpc.push(a);return S.err?no(S.err[0],S.err[1]):ok(S.data)},
  functions:{invoke:(f,o)=>{fx.fn.push(f);return ok({exists:true})}},channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}};
 window.supabase={createClient:()=>client}})();
"""


def serve(route):
    u = route.request.url
    if not u.startswith(HOST):
        return route.abort()
    fp = os.path.join(REPO, u[len(HOST):].split('?')[0].lstrip('/'))
    if not os.path.isfile(fp):
        return route.fulfill(status=404, body='nf')
    route.fulfill(status=200, body=open(fp, 'rb').read(), headers={'Content-Type': mimetypes.guess_type(fp)[0] or 'text/html'})


def attempt(br, page, scene, phone='901234567', pin='654321'):
    ctx = br.new_context(viewport={'width': 1200, 'height': 850})
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*', serve)
    pg.add_init_script(FAKE.replace('__S__', json.dumps(scene)))
    pg.goto(HOST + '/' + page + '.html', wait_until='load')
    ph, pw, er = PAGES[page]
    pg.wait_for_selector(ph, state='visible', timeout=20000)
    pg.fill(ph, phone); pg.fill(pw, pin); pg.press(pw, 'Enter')
    try:
        pg.wait_for_function("s=>{const e=document.querySelector(s);return e&&e.textContent.trim()&&!/ekshiril/.test(e.textContent)}", arg=er, timeout=6000)
    except Exception:
        pass
    r = pg.evaluate("s=>({fx:window.__fx,msg:(document.querySelector(s)||{}).textContent||'',form:!!document.querySelector(s)})", er)
    ctx.close()
    return r, errs


with sync_playwright() as p:
    br = p.chromium.launch()
    for page in PAGES:
        r, e = attempt(br, page, {'data': {'ok': True, 'key': 'K' * 48}})
        ck(page + ': login_start telefon va parol bilan so‘raladi', r['fx']['rpc'][:1] == [{'p_phone': r['fx']['rpc'][0]['p_phone'] if r['fx']['rpc'] else '', 'p_pin': '654321'}] and r['fx']['rpc'][0]['p_phone'][-9:] == '901234567', r['fx'])
        ck(page + ': kalit bilan kiradi (PIN yuborilmaydi)', [x['password'] for x in r['fx']['pw']] == ['K' * 48] and r['fx']['pw'][0]['email'] == '998901234567@accounts.newaction.invalid', r['fx'])
        r, e1 = attempt(br, page, {'data': {'ok': True}})
        ck(page + ': kalitsiz (1-bosqich) PIN bilan kiradi', [x['password'] for x in r['fx']['pw']] == ['654321'], r['fx'])
        r, e2 = attempt(br, page, {'data': {'ok': False, 'error': 'Telefon raqami yoki parol noto‘g‘ri.'}})
        ck(page + ': xato parol — to‘g‘ridan-to‘g‘ri urinilmaydi', r['fx']['pw'] == [] and 'noto‘g‘ri' in r['msg'], r)
        r, e3 = attempt(br, page, {'data': {'ok': False, 'locked': True, 'error': LOCK}})
        ck(page + ': qulf — kutish vaqti ko‘rinadi', r['msg'].strip() == LOCK and r['fx']['pw'] == [], r)
        ck(page + ': qulfda hisob ochish chaqirilmaydi', 'student-activate' not in r['fx']['fn'], r['fx']['fn'])
        r, e4 = attempt(br, page, {'err': ['canceling statement due to statement timeout', '57014']})
        ck(page + ': server javob bermasa — aloqa xabari', 'Server bilan aloqa' in r['msg'] and 'noto‘g‘ri' not in r['msg'], r)
        r, e5 = attempt(br, page, {'err': ['Could not find the function', 'PGRST202']})
        ck(page + ': funksiya yo‘q bo‘lsa eskicha ishlaydi', [x['password'] for x in r['fx']['pw']][:1] == ['654321'] and 'noto‘g‘ri' in r['msg'], r)
        ck(page + ': JS xato yo‘q', not (e + e1 + e2 + e3 + e4 + e5), e + e1 + e2 + e3 + e4 + e5)
    r, e = attempt(br, 'marketing', {'data': {'ok': False, 'error': 'x'}}, '902101122', '9081')
    ck('marketing: production’da namuna PIN ishlamaydi', 'noto‘g‘ri' in r['msg'], r)
    br.close()
print(f'NATIJA: {n[0]-len(fails)} OK, {len(fails)} FAIL')
raise SystemExit(1 if fails else 0)
