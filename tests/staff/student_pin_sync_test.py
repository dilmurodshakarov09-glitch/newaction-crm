"""O'quvchi paroli qaytib qolmasligi (soxta Supabase, versiyali). Ishga tushirish: python3 tests/staff/student_pin_sync_test.py
 1) boshqa xodim parolni almashtirgan paytda shu panel saqlasa (konflikt) va keyin yana saqlasa — yangi parol ham, boshqa xodim hodisasi ham qoladi;
 2) tahrirlash oynasi ochiq turganda ma'lumot yangilansa, kiritilgan parol yo'qolmaydi; faqat ism o'zgartirilsa parolga tegilmaydi;
 3) server parolni qabul qilmasa — CRM'da avvalgi parol qoladi va qizil xabar;
 4) sahifa tayanchsiz (sbase yo'q) navbat bilan ochilsa — serverdagi parol ustun."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8801
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
K = 'newActionDirectorSharedV1'


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:500])
    if not c: fails.append(n)


def st(i, name, role, br):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': '+998 90 000 00 0' + str(len(name) % 9), 'branch': br, 'pin': None, 'status': 'Faol', 'v': 1}


REG = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon'), st('A-026', 'Test Admin', 'Administrator', '26-mikrorayon'), st('D-001', 'Test Direktor', 'Direktor', 'Markaz')], 'history': []}
ROLE = {'D-001': 'super_admin', 'FM-026': 'manager', 'A-026': 'admin'}
F = time.strftime('%Y-%m-01')
SH = {'groups': [{'days': ['tue', 'thu'], 'name': 'A 214', 'time': '10:30', 'room': '1', 'price': 480000, 'branch': '26-mikrorayon', 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06',
                  'teacher': 'Miss Test', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}],
      'people': [{'id': 'p1', 'name': 'Bir Oquvchi', 'phone': '+998 90 111 22 33', 'pin': '1111', 'directions': ['Ingliz tili']}, {'id': 'p2', 'name': 'Ikki Oquvchi', 'phone': '+998 90 111 22 44', 'pin': '2222', 'directions': ['Ingliz tili']}],
      'enrollments': [{'id': 'e%d' % i, 'group': 'A 214', 'joined': F, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}} for i in (1, 2)], 'events': [], 'marketingShares': {}}
FAKE = r"""(()=>{const fx=window.__fx={calls:[],reject:false,profile:__P__,db:JSON.parse(sessionStorage.getItem('__db')||'null')||__DB__};const keep=()=>sessionStorage.setItem('__db',JSON.stringify(fx.db));keep();
 const c=x=>JSON.parse(JSON.stringify(x)),ok=d=>Promise.resolve({data:d,error:null});
 fx.other=f=>{const r=fx.db['newActionDirectorSharedV1'];f(r.data);r.version++;keep()};
 const from=t=>{let keys=null;const rows=()=>t==='profiles'?[fx.profile]:t==='app_state'?Object.keys(fx.db).filter(k=>!keys||keys.includes(k)).map(k=>({key:k,...c(fx.db[k])})):[];
  const o={select:()=>o,order:()=>o,limit:()=>o,eq:(a,v)=>{if(a==='key')keys=[v];return o},in:(a,v)=>{keys=v;return o},maybeSingle:()=>ok(rows()[0]||null),single:()=>ok(rows()[0]||null),then:(a,b)=>ok(rows()).then(a,b)};return o};
 window.supabase={createClient:()=>({from,auth:{getSession:()=>ok({session:{user:{id:'u1'},access_token:'t'}}),getUser:()=>ok({user:{id:'u1'}}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},
  rpc:(n,a)=>{if(n==='state_acl')return ok({all:true,rw:[],deny:[],prefix_rw:[]});if(n==='state_put'){const r=fx.db[a.p_key];if((r?r.version:0)!==a.p_version)return Promise.resolve({data:null,error:{message:'conflict'}});fx.db[a.p_key]={data:c(a.p_data),version:(r?r.version:0)+1};keep();return ok(fx.db[a.p_key].version)}return ok(null)},
  functions:{invoke:(n,o)=>{fx.calls.push([n,o.body]);if(fx.reject)return Promise.resolve({data:null,error:{context:{json:()=>Promise.resolve({error:'Bu o‘quvchi boshqa filialda.'})}}});return ok({saved:true,updated:true})}},
  channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}})}})();"""


def page(br, panel, sid, extra=None):
    ctx = br.new_context(viewport={'width': 1500, 'height': 1000}); pg = ctx.new_page(); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    prof = {'id': 'u1', 'full_name': 'Test', 'phone': '+998900000001', 'role': ROLE[sid], 'branch_id': 'b', 'active': True}
    db = {K: {'data': SH, 'version': 5}, 'newActionStaffRegistryV1': {'data': REG, 'version': 1}, 'newActionDemoOffV1': {'data': 1, 'version': 1}}
    seed = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, K: SH, 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}, 'newActionCloudUserV1': {'name': 'Test', 'role': ROLE[sid]},
            'newActionCloudAuthV1': {'access_token': 't', 'user': {'id': 'u1'}}, 'newActionSyncReadyV1': 'u1', 'newActionSyncRecoverV1': '1', 'newActionSyncVerV2': {K: 5, 'newActionStaffRegistryV1': 1, 'newActionDemoOffV1': 1}}
    seed.update(extra or {})
    fake = FAKE.replace('__P__', json.dumps(prof)).replace('__DB__', json.dumps(db))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.fulfill(body=fake, content_type='text/javascript') if 'supabase' in r.request.url else r.abort())
    pg.add_init_script("(()=>{const s=%s;if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1))})()" % json.dumps(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html'); pg.wait_for_timeout(3500)
    return pg


srvd = lambda pg: pg.evaluate("()=>__fx.db['%s'].data" % K)
pin = lambda pg, i='p1': [p.get('pin') for p in srvd(pg)['people'] if p['id'] == i][0]
EV = "e=>DirectorStore.event('note',{personId:'p2',text:e})"


def edit_open(pg, panel):
    pg.evaluate("()=>showDirectorView('groups')") if panel == 'director' else pg.locator('a[data-manager-view=groups]').first.click()
    pg.wait_for_timeout(700); pg.locator('button.group-open[data-group="A 214"]').first.click(); pg.wait_for_timeout(800)
    pg.locator('[data-student-profile]').first.click(); pg.wait_for_timeout(700)
    pg.locator('[data-profile-edit]:visible').first.click(); pg.wait_for_timeout(400)
    return pg.locator('dialog[open]').last


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for panel, sid in [('director', 'D-001'), ('manager', 'FM-026'), ('admin', 'A-026')]:
            pg = page(br, panel, sid)
            pg.wait_for_timeout(2500)
            ck(panel + ': sinxron holat', pg.evaluate("()=>NASync.status()") == 'saved', pg.evaluate("()=>NASync.status()"))
            pg.evaluate("()=>__fx.other(d=>{d.people[0].pin='5555';d.events.push({id:'b1',type:'person-edit',personId:'p1',at:'x',text:'B'})})")
            for t in ('bir', 'ikki', 'uch'):
                pg.evaluate("t=>{DirectorStore.event('note',{personId:'p2',text:t});DirectorStore.save()}", t); pg.wait_for_timeout(1900)
            d = srvd(pg); tx = [e.get('text') for e in d['events']]
            ck(panel + ' 1: konfliktdan keyin boshqa xodim bergan parol saqlandi', pin(pg) == '5555', pin(pg))
            ck(panel + ' 1: hech qaysi hodisa yo‘qolmadi', all(t in tx for t in ('B', 'bir', 'ikki', 'uch')), tx)
            dl = edit_open(pg, panel)
            pid = pg.evaluate("n=>DirectorStore.data.people.find(p=>p.name===n).id", dl.locator('[name=name]').input_value())
            # 2) oyna ochiq turganda boshqa xodim o'zgarishi keladi (poll 15 s)
            pg.evaluate("()=>__fx.other(d=>{d.people.forEach(p=>p.note='B izohi');d.events.push({id:'b2',type:'note',personId:'p2',at:'x',text:'B2'})})")
            pg.wait_for_timeout(16500)
            if pg.locator('dialog[open] [name=pin]').count() == 0: dl = edit_open(pg, panel)
            dl = pg.locator('dialog[open]').last; dl.locator('[name=pin]').fill('7070'); dl.locator('button[type=submit]').click(); pg.wait_for_timeout(2500)
            ck(panel + ' 2: oyna ochiq turganda kiritilgan parol saqlandi', pin(pg, pid) == '7070', pin(pg, pid))
            c = pg.evaluate("()=>__fx.calls.filter(x=>x[0]==='set-student-pin')")
            ck(panel + ' 2: serverga o‘quvchi id bilan yuborildi', len(c) == 1 and c[0][1].get('pid') == pid and c[0][1]['password'] == '7070', c)
            # 3) rad etilsa
            pg.evaluate("()=>{__fx.reject=true}")
            dl = edit_open(pg, panel); dl.locator('[name=pin]').fill('8080'); dl.locator('button[type=submit]').click(); pg.wait_for_timeout(700)
            ck(panel + ' 3: xabar chiqdi', 'O‘ZGARMADI' in pg.locator('body').inner_text())
            pg.wait_for_timeout(2500)
            ck(panel + ' 3: rad etilgan parol yozilmadi', pin(pg, pid) == '7070' and pg.evaluate("i=>DirectorStore.person(i).pin", pid) == '7070', pin(pg, pid))
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
            # 4) tayanchsiz navbat
            old = json.loads(json.dumps(SH)); old['people'][0]['pin'] = '0001'; old['events'] = [{'id': 'loc', 'type': 'note', 'text': 'mahalliy'}]
            pg = page(br, panel, sid, {K: old, 'newActionSyncDirtyV1': [K], 'newActionSyncVerV2': {K: 3, 'newActionStaffRegistryV1': 1, 'newActionDemoOffV1': 1}})
            pg.wait_for_timeout(2500)
            ck(panel + ' 4: serverdagi parol ustun, mahalliy yangi yozuv qo‘shildi', pin(pg) == '1111' and any(e['id'] == 'loc' for e in srvd(pg)['events']), srvd(pg)['events'])
            pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
