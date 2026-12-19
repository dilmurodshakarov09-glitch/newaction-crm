"""Bulut bilan aloqa yo'q paytda ochilgan panel testi (soxta Supabase, haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/staff/cloud_retry_test.py

Holat (2026-12-19): baza uzilganda ochilgan direktor paneli jim holda oflayn qolgan, yangi xodimning
bulut hisobi yaratilmagan va hech qanday ogohlantirish chiqmagan. Test tekshiradi:
 - panel bulutga ulana olmasa: qizil holat + «Bulut bilan aloqa yo‘q» banneri;
 - aloqa tiklanganda: «aloqa tiklandi — Yangilash» banneri (sahifa o'zi yangilanmaydi);
 - aloqa yo'q paytda qo'shilgan xodim navbatda turadi (qizil xabar), aloqa tiklangach o'zi yuboriladi;
 - server rad etsa (400) navbatdan chiqadi, tarmoq/5xx xatosida navbatda qoladi;
 - navbat sahifa yangilanganda ham saqlanadi;
 - bulutsiz (namuna) rejimda hech narsa yuborilmaydi va xabar chiqmaydi.
director, manager, admin — uchalasi."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8783
PK = 'newActionCloudStaffPendingV1'
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


def staff(i, name, role, ph, br):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': None, 'status': 'Faol', 'v': 1}


REG = {'list': [staff('FM-026', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon'),
                staff('A-026', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon'),
                staff('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz')], 'history': []}
ROLE = {'D-001': 'super_admin', 'FM-026': 'manager', 'A-026': 'admin'}

# Soxta supabase-js: window.__fx.down=true bo'lsa har so'rov "Failed to fetch" xatosi bilan qaytadi.
FAKE = r"""
(()=>{const up=sessionStorage.getItem('__fxUp')==='1';
 const fx=window.__fx={down:!up,reject:false,netFail:false,calls:[],profile:__PROFILE__};
 const ok=d=>Promise.resolve({data:d,error:null}),bad=()=>Promise.resolve({data:null,error:{message:'Failed to fetch'}});
 const chain=(tbl)=>{const r=(single)=>fx.down?bad():ok(tbl==='profiles'?(single?fx.profile:[fx.profile]):(single?null:[]));
  const o=new Proxy(function(){}, {get:(t,p)=>{if(p==='then')return (a,b)=>r(false).then(a,b);if(p==='maybeSingle'||p==='single')return ()=>r(true);return ()=>o}});return o};
 const client={
  auth:{getSession:()=>ok({session:{user:{id:'u1'},access_token:'t'}}),
        getUser:()=>fx.down?Promise.resolve({data:{user:null},error:{message:'Failed to fetch'}}):ok({user:{id:'u1'}}),
        onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null),updateUser:()=>ok(null)},
  from:t=>chain(t),
  rpc:n=>{if(fx.down)return bad();if(n==='state_acl')return ok({all:true,rw:[],deny:[],prefix_rw:[]});return ok(null)},
  functions:{invoke:(n,o)=>{fx.calls.push({n,body:o&&o.body});
   if(fx.down||fx.netFail)return Promise.resolve({data:null,error:{name:'FunctionsFetchError',message:'Failed to send a request',context:{}}});
   if(fx.reject)return Promise.resolve({data:null,error:{name:'FunctionsHttpError',context:{status:400,json:()=>Promise.resolve({error:'Ism, telefon va rolni tekshiring.'})}}});
   return ok({message:'Hisob yaratildi.'})}},
  channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}};
 window.supabase={createClient:()=>client};
})();
"""


def seed(sid, cloud=True):
    s = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG,
         'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
         'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}
    if cloud:
        s['newActionCloudUserV1'] = {'name': 'Test', 'role': ROLE[sid]}
        s['newActionCloudAuthV1'] = {'access_token': 't', 'user': {'id': 'u1'}}
        s['newActionSyncReadyV1'] = 'u1'
    return s


def init_js(s, cloud=True, role='super_admin'):
    prof = json.dumps({'id': 'u1', 'full_name': 'Test', 'phone': '+998900000003', 'role': role, 'branch_id': None, 'active': True, 'position': ''})
    js = ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
          "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1));sessionStorage.setItem('naGuardRl','1')}catch(e){}})();") % json.dumps(s)
    if cloud:
        js += FAKE.replace('__PROFILE__', prof)
    return js


def reg(pg):
    return pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionStaffRegistryV1')||'null')")


def pend(pg):
    return pg.evaluate("k=>JSON.parse(localStorage.getItem(k)||'[]')", PK)


def toasts(pg):
    return pg.evaluate("()=>Array.from(document.querySelectorAll('div')).filter(d=>d.style.position==='fixed'&&d.style.bottom==='16px').map(d=>d.textContent)")


def add_api(pg, i, name, role, phone, branch, pin='654321', position=None):
    pg.evaluate("""([i,name,role,phone,branch,pin,position])=>{const r=NewActionStaff.read();
      r.list.push({id:i,name,role,position:position||role,phone,branch,pin,status:'Faol',v:1});NewActionStaff.write(r)}""",
                [i, name, role, phone, branch, pin, position])


def calls(pg, name):
    return [c for c in pg.evaluate('()=>window.__fx.calls') if c['n'] == 'create-staff' and (c['body'] or {}).get('fullName') == name]


def banner(pg):
    return pg.evaluate("()=>{const b=document.getElementById('naSyncDown');return b?b.textContent:''}")


def badge(pg):
    return pg.evaluate("()=>{const b=document.getElementById('naCloudBadge');return b?b.textContent:''}")


def run(br, panel, sid, new_role, new_branch):
    print('---', panel)
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid), True, ROLE[sid]))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    # 1) bulut ishlamayapti -> ko'rinadigan ogohlantirish
    ck(f'{panel}: holat belgisi qizil «aloqa yo‘q»', 'aloqa yo‘q' in badge(pg), badge(pg))
    ck(f'{panel}: «Bulut bilan aloqa yo‘q» banneri chiqdi', 'Bulut bilan aloqa yo‘q' in banner(pg), banner(pg))
    # 2) aloqa yo'q paytda xodim qo'shildi
    if panel == 'director':
        pg.evaluate("()=>showDirectorView('staff')"); pg.wait_for_timeout(900)
        pg.locator('#st-add').click(); pg.wait_for_timeout(300)
        d = pg.locator('dialog.sx2-dialog[open]').last
        d.locator('select[name=role]').select_option('Mobilograf'); pg.wait_for_timeout(200)
        d.locator('input[name=name]').fill('Mobil Test')
        d.locator('input[name=phone]').fill('97 000 00 09')
        d.locator('input[name=birth]').fill('2000-01-01')
        d.locator('input[name=pin]').fill('123456')
        d.locator('footer .primary').click()
        name = 'Mobil Test'
    else:
        name = 'Yangi ' + panel
        add_api(pg, 'N-' + panel, name, new_role, '+998 97 000 00 19', new_branch)
    pg.wait_for_timeout(1200)
    m = next((x for x in reg(pg)['list'] if x['name'] == name), None)
    ck(f'{panel}: xodim shu brauzerda saqlandi', bool(m), reg(pg))
    mid = str(m['id']) if m else '?'
    ck(f'{panel}: aloqa yo‘q — bulutga hali yuborilmadi', len(calls(pg, name)) == 0, calls(pg, name))
    ck(f'{panel}: yuborilmagan xodim navbatda ({PK})', mid in pend(pg), pend(pg))
    t = toasts(pg)
    ck(f'{panel}: qizil xabar: hisob yaratilmadi, keyin o‘zi yuboriladi', any(name in x and 'aloqa yo‘q' in x for x in t), t)
    # 3) aloqa tiklandi
    pg.evaluate("()=>{window.__fx.down=false;window.__fx.calls=[];window.dispatchEvent(new Event('online'))}")
    pg.wait_for_timeout(1500)
    ck(f'{panel}: «aloqa tiklandi» banneri + Yangilash tugmasi', 'tiklandi' in banner(pg) and pg.locator('#naSyncDown button').count() == 1, banner(pg))
    c = calls(pg, name)
    ck(f'{panel}: navbatdagi xodim bulutga yuborildi (1 marta)', len(c) == 1, c)
    if c:
        b = c[0]['body']
        if panel == 'director':
            ck('director: role=marketing, position=Mobilograf, filial yo‘q, parol', b['role'] == 'marketing' and b['position'] == 'Mobilograf' and b['branchName'] is None and b['password'] == '123456' and b['active'] is True, b)
        else:
            ck(f'{panel}: rol va parol to‘g‘ri', b['password'] == '654321' and b['active'] is True, b)
    ck(f'{panel}: navbat bo‘shadi', mid not in pend(pg), pend(pg))
    if panel == 'director':
        m2 = next((x for x in reg(pg)['list'] if str(x['id']) == mid), {})
        ck('director: yuborilgach PIN reyestrdan tozalandi', not m2.get('pin'), m2)
    ck(f'{panel}: sahifa o‘zi yangilanmadi', pg.evaluate("()=>!!document.getElementById('naSyncDown')"))
    # 4) server rad etsa (400) -> navbatdan chiqadi, xabar ko'rinadi
    pg.evaluate("()=>{window.__fx.reject=true;window.__fx.calls=[]}")
    add_api(pg, 'R-' + panel, 'Rad ' + panel, new_role, '+998 97 000 00 29', new_branch)
    pg.wait_for_timeout(1200)
    ck(f'{panel}: rad etilgan xodim yuborildi', len(calls(pg, 'Rad ' + panel)) == 1, pg.evaluate('()=>window.__fx.calls'))
    ck(f'{panel}: rad etilsa navbatda qolmaydi', ('R-' + panel) not in pend(pg), pend(pg))
    ck(f'{panel}: rad etish sababi ko‘rsatildi', any('tekshiring' in x for x in toasts(pg)), toasts(pg))
    # 5) tarmoq xatosi (profil bor, funksiya yetmadi) -> navbatda qoladi, keyin yuboriladi
    pg.evaluate("()=>{window.__fx.reject=false;window.__fx.netFail=true;window.__fx.calls=[]}")
    add_api(pg, 'F-' + panel, 'Tarmoq ' + panel, new_role, '+998 97 000 00 39', new_branch)
    pg.wait_for_timeout(1200)
    ck(f'{panel}: tarmoq xatosida navbatda qoladi', ('F-' + panel) in pend(pg), pend(pg))
    ck(f'{panel}: tarmoq xatosida qizil xabar', any(('Tarmoq ' + panel) in x and 'aloqa yo‘q' in x for x in toasts(pg)), toasts(pg))
    # 6) navbat sahifa yangilanganda saqlanadi va yuboriladi (aloqa bor)
    pg.evaluate("()=>{sessionStorage.setItem('__fxUp','1')}")
    pg.reload()
    pg.wait_for_timeout(5000)
    ck(f'{panel}: yangilangach navbatdagi xodim yuborildi', len(calls(pg, 'Tarmoq ' + panel)) >= 1, pg.evaluate('()=>window.__fx.calls'))
    ck(f'{panel}: yangilangach navbat bo‘sh', pend(pg) == [], pend(pg))
    ck(f'{panel}: aloqa bor — banner yo‘q', banner(pg) == '', banner(pg))
    real = [e for e in errs if 'map is not a function' not in e]
    ck(f'{panel}: JS xato yo‘q', not real, real)
    ctx.close()


def run_demo(br):
    print('--- director (bulutsiz namuna rejim)')
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed('D-001', cloud=False), cloud=False))
    pg.goto(f'http://127.0.0.1:{PORT}/director.html')
    pg.wait_for_timeout(2500)
    add_api(pg, 'X-1', 'Namuna Xodim', 'Supporter', '+998 97 000 00 49', '26-mikrorayon')
    pg.wait_for_timeout(1200)
    ck('namuna: navbat yozilmadi', pg.evaluate("k=>localStorage.getItem(k)", PK) is None)
    ck('namuna: bulut xabari chiqmadi', not any('☁' in x for x in toasts(pg)), toasts(pg))
    ck('namuna: banner yo‘q', banner(pg) == '', banner(pg))
    real = [e for e in errs if 'map is not a function' not in e]
    ck('namuna: JS xato yo‘q', not real, real)
    ctx.close()


with sync_playwright() as p:
    exe = os.environ.get('PW_CHROMIUM') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    try:
        br = p.chromium.launch()
    except Exception:
        br = p.chromium.launch(executable_path=exe)
    try:
        run(br, 'director', 'D-001', 'Supporter', '26-mikrorayon')
        run(br, 'manager', 'FM-026', 'Supporter', '26-mikrorayon')
        run(br, 'admin', 'A-026', 'O‘qituvchi', '26-mikrorayon')
        run_demo(br)
    finally:
        br.close()
        srv.terminate()
print('\nNATIJA:', 'hammasi OK' if not fails else 'FAIL: ' + '; '.join(fails))
raise SystemExit(1 if fails else 0)
