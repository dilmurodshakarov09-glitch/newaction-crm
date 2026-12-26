"""Tezlik o'lchovi (soxta ma'lumot, haqiqiy hajm; haqiqiy SQL funksiyalari lokal Postgres'da).
Ishga tushirish: python3 tests/perf/bench.py [director manager admin teacher supporter]   CPU=4 — protsessor 4 baravar sekin (telefon), LAT=200 — har so'rovga ms.
Chiqadi: ochilish (birinchi, takroriy, boshqa xodim o'zgartirgandan keyin), bo'lim almashtirish, davomat bosish, bekor turganda yuklama."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'sync')]
from playwright.sync_api import sync_playwright
import data as DATA
from fake_cloud import CLIENT
from pg_cloud import start, PgCloud, DS
REPO = os.environ.get('REPO') or os.path.dirname(os.path.dirname(HERE)); PORT = int(os.environ.get('PORT_', 8841))
CPU, LAT = float(os.environ.get('CPU', 4)), int(os.environ.get('LAT', 200)); PROF = os.environ.get('PROF'); ONLY = os.environ.get('ONLY')  # ONLY=2 — faqat takroriy ochilishgacha
WHO = {'director': ('dddddddd', 'dir', 'super_admin', 'Markaz'), 'manager': ('ffffffff', 'mgr', 'manager', '26-mikrorayon'), 'admin': ('99999999', 'adm', 'admin', '21-mikrorayon'),
       'teacher': ('a0000000', 'teacher', 'teacher', '26-mikrorayon'), 'supporter': ('c0000000', 'sup', 'supporter', '26-mikrorayon')}
want = [a for a in sys.argv[1:] if a in WHO] or list(WHO)
db = DATA.build(); G = start(os.environ.get('PGP', '55471'), db); G['U']['adm'] = '99999999-9999-9999-9999-999999999999'
G['psql'](f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{G['U']['adm']}','admin','{G['B21']}','Adm','+998908888888')")
for u, i in (('teacher', 'a0000000'), ('sup', 'c0000000')):  # hisob telefoni = xodimlar ro'yxatidagi telefon
    s = next(x for x in db['newActionStaffRegistryV1']['list'] if x['id'] == i); G['psql'](f"update public.profiles set phone='{s['phone']}',full_name='{s['name']}',branch_id='{G['B26']}' where id='{G['U'][u]}'")
CL = PgCloud(G, db['newActionStaffRegistryV1'], {v[0]: v[1] for v in WHO.values()})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
INIT = """(()=>{const s=%s;if(!localStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));localStorage.setItem('__s','1')}
 sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));sessionStorage.setItem('naTeacherSession',s.newActionAuthSessionV1.staffId);sessionStorage.setItem('naSupporterSession',s.newActionAuthSessionV1.staffId);
 const b=window.__b={lt:[],t0:performance.timeOrigin,saved:0};sessionStorage.setItem('__loads',+(sessionStorage.getItem('__loads')||0)+1);if(!sessionStorage.getItem('__t0'))sessionStorage.setItem('__t0',performance.timeOrigin);
 try{new PerformanceObserver(l=>{for(const e of l.getEntries())b.lt.push([e.startTime,e.duration])}).observe({type:'longtask',buffered:true})}catch(e){}
 const iv=setInterval(()=>{if(window.NASync&&NASync.status&&['saved','saving'].includes(NASync.status())){b.saved=Date.now();clearInterval(iv)}},20)})()"""
QUIET = """async()=>{ /* asosiy oqim 600 ms tinch turguncha */ const b=window.__b;for(;;){await new Promise(r=>setTimeout(r,150));const n=performance.now(),l=b.lt.length?Math.max(...b.lt.map(x=>x[0]+x[1])):0;if(b.saved&&n-l>600)return{t:performance.timeOrigin+Math.max(l,b.saved-performance.timeOrigin)-+sessionStorage.getItem('__t0'),loads:+sessionStorage.getItem('__loads'),block:Math.round(b.lt.reduce((a,x)=>a+x[1],0)),fcp:Math.round((performance.getEntriesByName('first-contentful-paint')[0]||{}).startTime||0),saved:Math.round(b.saved-+sessionStorage.getItem('__t0'))}}}"""
CLICK = """async([sel,i])=>{const e=[...document.querySelectorAll(sel)][i||0];if(!e)return null;const t=performance.now();e.click();const sync=performance.now()-t;await new Promise(r=>requestAnimationFrame(()=>setTimeout(r)));return [Math.round(sync),Math.round(performance.now()-t)]}"""


def opn(ctx, panel, tag):
    sid, _, role, branch = WHO[panel]; who = {'sid': sid, 'profile': {'id': 'u-' + sid, 'full_name': sid, 'phone': '+998900000001', 'role': role, 'branch_id': 'b', 'active': True}}
    pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    js = CLIENT.replace('%PORT%', str(PORT)).replace('%UID%', 'u-' + sid).replace("const net=q=>fetch(", "const D=()=>new Promise(r=>setTimeout(r,%d)),net=q=>Promise.all([D(),0]).then(()=>fetch(" % LAT, 1).replace(".then(r=>r.json())", ").then(r=>r.json())", 1)
    js = js.replace("getUser:()=>ok({user:U})", "getUser:()=>D().then(()=>({data:{user:U},error:null}))")
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.fulfill(body=js, content_type='text/javascript') if 'supabase' in r.request.url else r.abort())
    pg.route('**/__cloud', CL.route(who)); CL.log.clear()
    reg = {**db['newActionStaffRegistryV1']}
    pg.add_init_script(INIT % json.dumps({'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}, 'newActionCloudUserV1': {'name': sid, 'role': role}, 'newActionCloudAuthV1': {'access_token': 't', 'user': {'id': 'u-' + sid}}}))
    pg.cdp = ctx.new_cdp_session(pg); pg.cdp.send('Emulation.setCPUThrottlingRate', {'rate': CPU}); pg.cdp.send('Performance.enable')
    if PROF: pg.cdp.send('Profiler.enable'); pg.cdp.send('Profiler.setSamplingInterval', {'interval': 500}); pg.cdp.send('Profiler.start')
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html', wait_until='commit'); r = None
    for _ in range(6):
        try: r = pg.evaluate(QUIET); break
        except Exception as e:
            if 'context' not in str(e) and 'navigat' not in str(e): raise
            pg.wait_for_load_state('commit')
    print(f"  {tag:<34} tayyor {r['t']/1000:5.1f} s · birinchi ko‘rinish {r['fcp']/1000:4.1f} s · bulut {r['saved']/1000:4.1f} s · band {r['block']/1000:4.1f} s · yuklanish {r['loads']} marta · so‘rov {len(CL.log)}", flush=True); pg.r = r
    m = {x['name']: x['value'] for x in pg.cdp.send('Performance.getMetrics')['metrics']}
    if PROF: print('   vaqt taqsimoti: skript %.1f · joylashuv %.1f · uslub %.1f · hammasi %.1f s' % (m['ScriptDuration'], m['LayoutDuration'], m['RecalcStyleDuration'], m['TaskDuration']))
    if PROF: prof(pg, f'{panel}-{tag}')
    return pg


def prof(pg, name, top=26):
    p = pg.cdp.send('Profiler.stop')['profile']; dt = p['timeDeltas']; ns = {n['id']: n for n in p['nodes']}; self_ = {}
    for s, d in zip(p['samples'], dt): self_[s] = self_.get(s, 0) + d
    par = {c: n['id'] for n in p['nodes'] for c in n.get('children', [])}
    nm = lambda n: f"{n['callFrame']['functionName'] or '(anon)'}@{n['callFrame']['url'].split('/')[-1]}:{n['callFrame']['lineNumber'] + 1}:{n['callFrame']['columnNumber'] + 1}"
    S, I = {}, {}
    for i, t in self_.items():
        k = nm(ns[i]); S[k] = S.get(k, 0) + t; seen = set(); j = i
        while j is not None:
            k = nm(ns[j])
            if k not in seen: seen.add(k); I[k] = I.get(k, 0) + t
            j = par.get(j)
    print('   --- o‘zi (ms)', name); [print(f'     {v/1000:7.0f}  {k}') for k, v in sorted(S.items(), key=lambda x: -x[1])[:top] if '(idle)' not in k and '(program)' not in k]
    print('   --- ichidagilar bilan (ms)'); [print(f'     {v/1000:7.0f}  {k}') for k, v in sorted(I.items(), key=lambda x: -x[1])[:top + 14] if '(idle)' not in k and '(root)' not in k and '(program)' not in k]


def clicks(pg, panel):
    if panel in ('teacher', 'supporter') and pg.evaluate("()=>document.querySelector('#app-root').hidden"): raise SystemExit(panel + ': panel ochilmadi (kirish ekrani turibdi)')
    vs = pg.evaluate("()=>[...new Set([...document.querySelectorAll('nav [data-view],nav [data-manager-view]')].map(a=>a.dataset.view||a.dataset.managerView))]"); out = []
    for v in vs:
        r = pg.evaluate(CLICK, [f'nav [data-view="{v}"],nav [data-manager-view="{v}"]', 0]); pg.wait_for_timeout(500)
        if r: out.append((v, r[1]))
    out.sort(key=lambda x: -x[1]); a = [x[1] for x in out]
    print(f"  bo‘lim almashtirish                o‘rtacha {sum(a)/len(a)/1000:4.2f} s · eng sekin: " + ', '.join(f'{v} {t/1000:.2f}' for v, t in out[:6]), flush=True); return sum(a) / len(a)


def tdur(pg): return next(m['value'] for m in pg.cdp.send('Performance.getMetrics')['metrics'] if m['name'] == 'TaskDuration')


with sync_playwright() as pw:
    br = pw.chromium.launch(); res = {}
    try:
        for p in want:
            print(f'{p} (CPU {CPU:g}×, kechikish {LAT} ms)', flush=True); ctx = br.new_context(viewport={'width': 1366, 'height': 768})
            pg = opn(ctx, p, '1. birinchi ochilish'); pg.wait_for_timeout(3500); pg.close()
            pg = opn(ctx, p, '2. takroriy ochilish'); pg.wait_for_timeout(2500); pg.close()
            if ONLY == '2': ctx.close(); continue
            G['psql'](f"update app_private.app_state_store set data=jsonb_set(data,'{{enrollments}}',(select jsonb_agg(e||jsonb_build_object('note','yangi {time.time()}')) from jsonb_array_elements(data->'enrollments') e)), version=version+1 where key='{DS}'")
            pg = opn(ctx, p, '3. boshqalar o‘zgartirgach'); pg.wait_for_timeout(2500)
            if PROF: pg.cdp.send('Profiler.start')
            clicks(pg, p); clicks(pg, p)
            if PROF: prof(pg, p + '-bo‘limlar'); pg.cdp.send('Profiler.start')
            # davomat: DirectorStore orqali (panel tugmasi ham shuni chaqiradi) -> saqlash
            CL.log.clear(); a = pg.evaluate("""async n=>{const S=window.DirectorStore||(k=>{const d=JSON.parse(localStorage.getItem(k));return{data:d,save:()=>localStorage.setItem(k,JSON.stringify(d))}})('newActionDirectorSharedV1'),e=S.data.enrollments.filter(x=>x.status==='Faol')[n],d=new Date().toISOString().slice(0,10);const o=[];for(const m of ['present','absent','late']){const t=performance.now();e.marks[d]=m;S.data.events.push({id:'b'+Math.random(),type:'attendance',at:new Date().toISOString(),date:d,group:e.group,personId:e.personId,enrollmentId:e.id,actor:'x',text:m});S.save();o.push(Math.round(performance.now()-t));await new Promise(r=>setTimeout(r,60))}
              const t=performance.now();while(NASync.status()!=='saved')await new Promise(r=>setTimeout(r,30));return[o,Math.round(performance.now()-t),e.id,d]}""", want.index(p))  # har panel o'z o'quvchisini belgilaydi: baza umumiy, aks holda keyingi panelda o'zgarish qolmaydi
            sv = '' if p == 'supporter' else str(G['psql'](f"select e->'marks'->>'{a[3]}' from app_private.app_state_store, jsonb_array_elements(data->'enrollments') e where key='{DS}' and e->>'id'='{a[2]}'")).strip()
            if p != 'supporter' and sv != 'late': print('  XATO: davomat serverga yetmadi:', repr(sv), flush=True)
            print(f"  davomat belgisi                    bosilganda {a[0]} ms qotadi · serverga {a[1]/1000:.1f} s da saqlandi · {[(x[1], x[3], x[4]) for x in CL.log][:6]}", flush=True)
            if PROF: prof(pg, p + '-saqlash'); pg.cdp.send('Profiler.start')
            pg.wait_for_timeout(3000); t = tdur(pg); pg.wait_for_timeout(20000); print(f"  bekor turganda                     20 s ichida {tdur(pg)-t:.1f} s protsessor", flush=True)
            if PROF: prof(pg, p + '-bekor')
            print('  JS xato:', pg.errs[:3]) if pg.errs else None; ctx.close()
    finally:
        srv.kill(); br.close(); G['stop']() if callable(G.get('stop')) else None
