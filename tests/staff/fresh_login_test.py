"""Bo'sh (yangi yoki tozalangan) brauzerda direktor/menejer/admin kira olishi (soxta Supabase). Hodisa 2026-12-22: parol to'g'ri,
lekin brauzerda xodimlar ro'yxati yo'qligi uchun panel kiritmagan. Ishga tushirish: python3 tests/staff/fresh_login_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8803
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); fails = []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:500])
    if not c: fails.append(n)


def st(i, n, r, ph, br): return {'id': i, 'name': n, 'role': r, 'position': r, 'phone': ph, 'branch': br, 'pin': '777777', 'status': 'Faol', 'v': 3}


# direktorning reestrdagi telefoni hisobdagidan boshqa (haqiqiy holatdagidek)
REG = {'list': [st('FM-1', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '26-mikrorayon'), st('AD-1', 'Test Admin', 'Administrator', '+998 90 000 00 02', '26-mikrorayon'), st('D-001', 'Test Direktor', 'Direktor', '+998 90 123 45 67', 'Markaz')], 'history': []}
FAKE = r"""(()=>{const c=x=>JSON.parse(JSON.stringify(x)),ok=d=>Promise.resolve({data:d,error:null}),P=__P__,fx=window.__fx={db:JSON.parse(sessionStorage.getItem('__db')||'null')||__DB__,puts:JSON.parse(sessionStorage.getItem('__puts')||'[]')};
 const inn=()=>localStorage.getItem('__in')==='1',user=()=>inn()?{id:'u1'}:null;
 const from=t=>{let keys=null;const rows=()=>!inn()?[]:t==='profiles'?[P]:t==='app_state'?Object.keys(fx.db).filter(k=>!keys||keys.includes(k)).map(k=>({key:k,...c(fx.db[k])})):[];
  const o={select:()=>o,order:()=>o,limit:()=>o,eq:(a,v)=>{if(a==='key')keys=[v];return o},in:(a,v)=>{keys=v;return o},maybeSingle:()=>ok(rows()[0]||null),single:()=>ok(rows()[0]||null),then:(a,b)=>ok(rows()).then(a,b)};return o};
 window.supabase={createClient:()=>({from,auth:{getSession:()=>ok({session:user()&&{user:user(),access_token:'t'}}),getUser:()=>ok({user:user()}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),
   signInWithPassword:({password})=>{if(password!=='246810')return Promise.resolve({data:null,error:{message:'Invalid login credentials'}});localStorage.setItem('__in','1');return ok({})},signOut:()=>{localStorage.removeItem('__in');return ok(null)}},
  rpc:(n,a)=>{if(n==='staff_directory')return inn()?ok({list:c(fx.db.newActionStaffRegistryV1.data.list).map(x=>{delete x.pin;return x})}):Promise.resolve({data:null,error:{message:'Ruxsat yo‘q'}});if(n==='state_acl')return ok({all:true/* serverdagi state_acl_json: director/menejer/admin uchun true */,rw:['newActionDirectorSharedV1','newActionStaffRegistryV1'],deny:[],prefix_rw:[]});
   if(n==='state_put'){const r=fx.db[a.p_key];if((r?r.version:0)!==a.p_version)return Promise.resolve({data:null,error:{message:'conflict'}});fx.puts.push(a.p_key);if(a.p_key==='newActionStaffRegistryV1'&&P.role!=='super_admin')/* server state_merge: parolsiz yozuvga bazadagi pin qaytariladi */a.p_data={...a.p_data,list:a.p_data.list.map(x=>{const o=r.data.list.find(y=>y.id===x.id);return o&&!('pin'in x)?{...x,pin:o.pin}:x})};fx.db[a.p_key]={data:c(a.p_data),version:(r?r.version:0)+1};sessionStorage.setItem('__db',JSON.stringify(fx.db));sessionStorage.setItem('__puts',JSON.stringify(fx.puts));return ok(fx.db[a.p_key].version)}return ok(null)},
  functions:{invoke:()=>ok({})},channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}})}})();"""
with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--host-resolver-rules=MAP newactionedu.test 127.0.0.1'])
    try:
        only = os.environ.get('SEED')
        for panel, role, ph, extra in [('director', 'super_admin', '971234567', {}), ('manager', 'manager', '900000001', {}), ('admin', 'admin', '900000002', {}),
                                       ('director', 'super_admin', '971234567', {'newActionStaffRegistryV1': json.dumps({'list': [], 'history': []}), 'newActionSyncDirtyV1': '["newActionStaffRegistryV1"]', 'newActionSyncReadyV1': 'u1', 'newActionDemoOffV1': '1', 'newActionSyncVerV2': '{"newActionStaffRegistryV1":4}'})]:
            if only and not extra: extra = {'newActionStaffRegistryV1': json.dumps(REG)}
            nm = panel + (' (buzilgan navbat)' if extra else ' (bo‘sh brauzer)')
            prof = {'id': 'u1', 'full_name': 'Test', 'phone': '+998' + ph, 'role': role, 'branch_id': 'b', 'active': True}
            db = {'newActionStaffRegistryV1': {'data': REG, 'version': 4}, 'newActionDemoOffV1': {'data': 1, 'version': 1}, 'newActionDirectorSharedV1': {'data': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}}, 'version': 2}}
            ctx = br.new_context(viewport={'width': 1400, 'height': 900}); pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append((e.stack or str(e))[:500]))
            fake = FAKE.replace('__P__', json.dumps(prof)).replace('__DB__', json.dumps(db))
            pg.route('**/*', lambda r: r.fulfill(body=fake, content_type='text/javascript') if '/supabase-2' in r.request.url else (r.continue_() if 'newactionedu.test' in r.request.url else r.abort()))
            pg.add_init_script("(()=>{const s=%s;if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,s[k]);sessionStorage.setItem('__s','1')}})()" % json.dumps(extra))
            pg.goto(f'http://newactionedu.test:{PORT}/{panel}.html'); pg.wait_for_timeout(2500)
            pg.fill('#auth-phone', ph); pg.fill('#auth-pin', '111111'); pg.locator('.auth-submit').click(); pg.wait_for_timeout(900)
            ck(nm + ': noto‘g‘ri parol rad etiladi', 'noto‘g‘ri' in pg.locator('.auth-msg').inner_text(), pg.locator('.auth-msg').inner_text())
            pg.fill('#auth-pin', '246810'); pg.locator('.auth-submit').click(); pg.wait_for_timeout(6500)
            ck(nm + ': to‘g‘ri parol bilan kirdi', not pg.locator('#auth-pin').is_visible() and pg.locator('#naSessGuard').count() == 0, pg.locator('body').inner_text()[:300])
            reg = pg.evaluate("()=>__fx.db.newActionStaffRegistryV1.data.list")
            ck(nm + ': serverdagi xodimlar ro‘yxati (parollari bilan) buzilmadi', len(reg) == 3 and all(x.get('pin') == '777777' for x in reg), reg)
            ck(nm + ': JS xato yo‘q', not errs, errs)
            ctx.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
