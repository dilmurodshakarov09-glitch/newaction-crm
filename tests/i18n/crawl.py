"""Tarjima qamrovi: panelning hamma bo'limlarini ru/kaa tilida ochib, o'zbekcha qolgan matnlarni chiqaradi (soxta katta ma'lumot).
python3 tests/i18n/crawl.py director [ru|kaa]     SHOT=/tmp/x — har bo'limdan surat"""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(REPO, 'tests/perf'), os.path.join(REPO, 'tests/sync')]
from playwright.sync_api import sync_playwright
import data as DATA
panel = sys.argv[1]; lang = sys.argv[2] if len(sys.argv) > 2 else 'ru'; PORT = 8860 + ['director', 'manager', 'admin', 'teacher', 'supporter', 'student', 'marketing', 'mobilograf'].index(panel) + (10 if lang == 'kaa' else 0)
BASE = f'http://127.0.0.1:{PORT}'; SHOT = os.environ.get('SHOT')
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
db = DATA.build(); SID = {'director': 'dddddddd', 'manager': 'ffffffff', 'admin': '99999999', 'teacher': 'a0000000', 'supporter': 'c0000000'}.get(panel, 'dddddddd')
seed = {k: v for k, v in db.items() if not (panel == 'director' and k == 'newActionContentV1')}
seed.update({'newActionDemoOffV1': '1', 'newActionCloudUserV1': {'name': 'T', 'role': {'director': 'super_admin'}.get(panel, panel)}, 'naUiLang': lang, 'newActionAuthSessionV1': {'staffId': SID, 'v': 1, 'at': 1}})
INIT = """(()=>{const s=%s;if(!localStorage.getItem('__s')){for(const k in s)try{localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]))}catch(e){console.log('SIG‘MADI '+k)}localStorage.setItem('__s','1')}
sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));sessionStorage.setItem('naTeacherSession',s.newActionAuthSessionV1.staffId);sessionStorage.setItem('naSupporterSession',s.newActionAuthSessionV1.staffId)})()""" % json.dumps(seed)
# ekrandagi (yoki yashirin) tarjima qilinmagan bo'laklar
GET = r"""()=>{const o={},sk='[data-noi18n],script,style,textarea,noscript,.opt,.pass,.ci';const w=document.createTreeWalker(document.body,4);let n;const cy=/[А-Яа-я]/;while(n=w.nextNode()){const e=n.parentElement;if(!e||e.closest(sk))continue;const t=n.data.replace(/\s+/g,' ').trim();if(!/[a-z]{2}/.test(t))continue;const og=n.textContent.replace(/\s+/g,' ').trim(),W=s=>s.match(/(?<![A-Za-z‘’'-])[a-z][a-z‘’']{2,}(?![A-Za-z])/g)||[],ow=new Set(W(og));if(og!==t&&(document.documentElement.lang==='kaa'||!W(t).some(w=>ow.has(w)&&!/^(mln|pdf|excel|ielts)$/.test(w))))continue;const k=(og!==t?'~':'')+t.slice(0,150);o[k]=(o[k]||0)+1}
document.querySelectorAll('[placeholder],[title],[aria-label]').forEach(e=>{if(e.closest(sk))return;for(const a of['placeholder','title','aria-label']){const t=(e.getAttribute(a)||'').trim();if(/[a-z]{3}/.test(t)&&!cy.test(t))o['@'+t.slice(0,150)]=1}});return o}"""
errs, left = [], {}; DEEP = int(os.environ.get('DEEP', 0)); T0 = time.time()
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:300])); pg.on('console', lambda m: 'SIG' in m.text and print(m.text))
    pg.route(lambda u: not u.startswith(BASE), lambda r: r.abort()); pg.on('dialog', lambda d: d.dismiss()); pg.add_init_script(INIT); pg.goto(f'{BASE}/{panel}.html'); pg.wait_for_timeout(4000)
    def grab():
        for k, v in pg.evaluate(GET).items(): left[k] = left.get(k, 0) + v
    grab(); vs = pg.evaluate("()=>[...new Set([...document.querySelectorAll('nav [data-view],nav [data-manager-view],[data-go]')].map(a=>a.dataset.view||a.dataset.managerView||a.dataset.go))]"); print(panel, lang, vs, flush=True)
    for i, v in enumerate(vs):
        try:
            pg.evaluate("v=>{const a=document.querySelector(`nav [data-view=\"${v}\"],nav [data-manager-view=\"${v}\"],[data-go=\"${v}\"]`);a&&a.click()}", v); pg.wait_for_timeout(500); grab()
            if SHOT: pg.screenshot(path=f'{SHOT}/{panel}-{i:02d}-{v}.png')
            n = pg.evaluate("()=>{window.__T=[...document.querySelectorAll('main [role=tab],main [data-tab],main .tab,main .tabs button,main .fin-tabs button,.staff-section-tabs button')].filter(e=>e.offsetParent);return Math.min(14,window.__T.length)}")
            for j in range(n): pg.evaluate("j=>{const e=window.__T[j];if(e&&e.isConnected)e.click()}", j); pg.wait_for_timeout(180); grab()
            if DEEP:  # bo'limdagi tugmalarni (har turidan bittadan) bosib chiqish
                nav = "v=>{document.querySelectorAll('dialog[open]').forEach(d=>d.close());const a=document.querySelector(`nav [data-view=\"${v}\"],nav [data-manager-view=\"${v}\"],[data-go=\"${v}\"]`);a&&a.click()}"
                pick = r'''v=>{window.__D=window.__D||new Set();const R=[...document.querySelectorAll('main')].find(m=>m.offsetParent)||document.body,o=[...R.querySelectorAll('button,summary,[role=button],[data-act],tbody tr,[data-group],[data-g]')].filter(e=>e.offsetParent&&!e.closest('.na-lang,nav')&&!/Chiqish$|⏻|🗑/.test(e.textContent));for(const e of o){const k=e.tagName+'|'+e.className+'|'+[...e.attributes].filter(a=>a.name.startsWith('data-')).map(a=>a.name+(/act|tab|go|gt/.test(a.name)?a.value:'')).join()+'|'+(e.className?'':e.textContent.slice(0,14).replace(/[0-9]/g,''));if(window.__D.has(k))continue;window.__D.add(k);e.click();return k}return null}'''
                for _ in range(DEEP):
                    if time.time() - T0 > int(os.environ.get("TMAX", 105)): break
                    pg.evaluate(nav, v); pg.wait_for_timeout(120); k = pg.evaluate(pick, v)
                    if not k: break
                    pg.wait_for_timeout(200); grab(); k2 = pg.evaluate(pick, v); pg.wait_for_timeout(120); grab()
        except Exception as e: errs.append(v + ': ' + str(e)[:200])
    br.close()
srv.terminate(); print('JS xato:', errs[:8])
names = set(re.findall(r'[A-Za-z‘’]+', ' '.join(str(x.get('name', '')) for x in db['newActionDirectorSharedV1']['people'] + db['newActionStaffRegistryV1']['list'])))
out = sorted(((k, v) for k, v in left.items() if any(re.match(r"^[a-zA-Z‘’']{2,}$", w) and w not in names for w in re.split(r'[\s\d.,:;()«»·—/-]+', k))), key=lambda x: -x[1]); print(len(out)); print('\n'.join(f'{v}\t{k}' for k, v in out[:int(os.environ.get("N", 150))]))
