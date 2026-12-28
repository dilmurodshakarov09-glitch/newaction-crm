"""Interfeys tili (i18n.js): soxta ma'lumot, bulutsiz.  python3 tests/i18n/i18n_test.py
1) o'zbekchada hech narsa o'zgarmaydi (lug'at yuklanmaydi); 2) ru/kaa da xarajat, guruh, lid shakllari bazaga o'zbekchadagi bilan AYNAN bir xil yoziladi;
3) kod o'qiydigan textContent/option.value — asl matn, ismlar tegilmaydi; 4) til almashtirish; 5) o'quvchi dars matni tarjima qilinmaydi."""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(REPO, 'tests/perf'), os.path.join(REPO, 'tests/sync')]
from playwright.sync_api import sync_playwright
import data as DATA
PORT = 8890; BASE = f'http://127.0.0.1:{PORT}'; fails = []
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:700]); c or fails.append(n)
db = DATA.build(); db['newActionDirectorSettingsDemoV1'] = {**(db.get('newActionDirectorSettingsDemoV1') or {}), 'courses': [{'id': 'c1', 'name': 'General English', 'direction': 'Ingliz tili', 'duration': 90, 'price': 300000, 'scope': 'all', 'branch': ''}]}
def mk(br, panel, lang, sid):
    seed = {k: v for k, v in db.items() if k != 'newActionContentV1'}
    seed.update({'newActionDemoOffV1': '1', 'newActionCloudUserV1': {'name': 'T', 'role': 'super_admin' if panel == 'director' else panel}, 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}})
    if lang: seed['naUiLang'] = lang
    pg = br.new_context(viewport={'width': 1440, 'height': 900}).new_page(); pg.errs = []; pg.req = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)[:300])); pg.on('request', lambda r: pg.req.append(r.url)); pg.on('dialog', lambda d: d.accept())
    pg.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
    pg.add_init_script("""(()=>{let q=7;Math.random=()=>{q=(q*16807)%%2147483647;return q/2147483647};const s=%s;if(!localStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));localStorage.setItem('__s','1')}sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));sessionStorage.setItem('naTeacherSession',s.newActionAuthSessionV1.staffId)})()""" % json.dumps(seed))
    pg.goto(f'{BASE}/{panel}.html'); pg.wait_for_timeout(3000); return pg
go = lambda pg, v: (pg.evaluate("v=>document.querySelector(`nav [data-view=\"${v}\"],nav [data-manager-view=\"${v}\"]`).click()", v), pg.wait_for_timeout(500))
# shaklni xodimdek to'ldirish: ro'yxatlardan oxirgi (haqiqiy) variant, maydonlarga bir xil qiymat
FILL = """async([sel,vals])=>{const f=[...document.querySelectorAll(sel)].pop();if(!f)return 'shakl yo‘q';const ev=e=>{e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))};const w=()=>new Promise(r=>setTimeout(r,60));
 for(const pass of [1,2])for(const name of [...new Set([...f.elements].map(e=>e.name).filter(Boolean))]){const e=f.elements[name];if(!e||e.length&&!e.options)continue;const was=e.value;if(e.disabled||e.type==='hidden'||e.type==='checkbox')continue;if(e.options){const o=[...e.options].filter(x=>!x.hidden&&!x.disabled&&x.value&&!/^__|^\\+/.test(x.value));if(o.length)e.value=o[Math.min(name==='method'||name==='source'?1:0,o.length-1)].value}else e.value=vals[name]??(e.type==='number'?'5':e.type==='date'?'2026-12-28':e.type==='time'?'06:00':e.value||'Sinov');if(e.value!==was||pass===1)ev(e);await w()}
 const d=Object.fromEntries(new FormData(f));f.requestSubmit?f.requestSubmit():0;await new Promise(r=>setTimeout(r,500));return JSON.stringify(d)}"""
DUMP = """()=>{const J=k=>JSON.parse(localStorage.getItem(k)||'null'),D=J('newActionDirectorSharedV1')||{},F=J('newActionFinanceMockV1')||{},L=J('newActionDirectorLeadsDemoV1');const cut=o=>JSON.parse(JSON.stringify(o,(k,v)=>/^(id|at|createdAt|updatedAt|created|stamp|time|date|enteredAt|v|rev)$/.test(k)&&typeof v!=='object'?0:v));
 return cut({g:D.groups.filter(g=>/^SINOV/.test(g.name)),ev:D.events.slice(-3),x:F.expenses.filter(x=>JSON.stringify(x).includes('Olim aka')),l:(Array.isArray(L)?L:L&&(L.leads||L.list)||[]).filter(l=>/Sinov Mijoz/.test(l.name||''))})}"""
with sync_playwright() as p:
    br = p.chromium.launch(); out = {}
    for lang in ('', 'ru', 'kaa'):
        n = lang or 'uz'; pg = mk(br, 'director', lang, 'dddddddd'); r = []
        go(pg, 'finance'); pg.evaluate("()=>document.querySelector('#view-finance [data-fin-tab=\"expenses\"]').click()"); pg.wait_for_timeout(400)
        r.append(pg.evaluate(FILL, ['form.fin-expense-form', {'amount': '15 000', 'title': 'Sinov xarajat', 'recipient': 'Olim aka', 'note': 'Kunlik'}]))
        go(pg, 'groups'); pg.evaluate("()=>document.querySelector('#view-groups .group-create-open').click()"); pg.wait_for_timeout(200)
        r.append(pg.evaluate(FILL, ['.group-create-form', {'name': 'SINOV 1', 'startDate': '2027-01-11', 'endDate': '2027-06-01', 'capacity': '6'}]))
        go(pg, 'leads'); pg.evaluate("()=>{const b=document.querySelector('#view-leads [data-new-lead]');b&&b.click()}"); pg.wait_for_timeout(300)
        r.append(pg.evaluate("()=>[...document.querySelectorAll('.group-conflict,.lead-create-dialog .err,[role=alert]')].map(e=>e.textContent.trim()).filter(Boolean).join('|')")); r.append(pg.evaluate(FILL, ['.lead-create-dialog form', {'name': 'Sinov Mijoz', 'phone': '+998901112233', 'note': 'keldi', 'phone2': '', 'naVideo': '', 'newSource': ''}]))
        out[n] = (r, pg.evaluate(DUMP)); ck(n + ': JS xato yo‘q', not pg.errs, pg.errs)
        if not lang:
            ck('uz: lug‘at yuklanmadi', not any('i18n-' in u for u in pg.req)); ck('uz: shakllar saqlandi', out['uz'][1]['g'] and out['uz'][1]['l'] and 'Olim aka' in json.dumps(out['uz'][1]['x']), out['uz'])
            ck('uz: til tugmasi bor', pg.locator('.na-lang').count() == 1); ck('uz: matn o‘zbekcha', 'Lidlar' in pg.inner_text('nav[aria-label="Asosiy menyu"]'))
            go(pg, 'home'); pg.select_option('.na-lang select', 'ru'); pg.wait_for_timeout(3000); ck('til almashdi (ru)', 'Лиды' in pg.inner_text('nav[aria-label="Asosiy menyu"]') and pg.evaluate("document.documentElement.lang") == 'ru')
            pg.select_option('.na-lang select', 'uz'); pg.wait_for_timeout(3000); ck('qaytdi (uz)', 'Lidlar' in pg.inner_text('nav[aria-label="Asosiy menyu"]'))
        else:
            ck(n + ': forma qiymatlari o‘zbekchadagidek', r == out['uz'][0], [(a, b) for a, b in zip(r, out['uz'][0]) if a != b])
            ck(n + ': bazaga yozilgani o‘zbekchadagidek', out[n][1] == out['uz'][1], {k: (out[n][1][k], out['uz'][1][k]) for k in out[n][1] if out[n][1][k] != out['uz'][1][k]})
            go(pg, 'students'); w = {'ru': 'Ученики', 'kaa': 'Oqıwshılar'}[lang]
            ck(n + ': bo‘lim tarjima qilingan', w in pg.inner_text('#view-students'), pg.inner_text('#view-students')[:200])
            ck(n + ': kod o‘qiydigan matn asl', pg.evaluate("document.querySelector('nav[aria-label=\"Asosiy menyu\"] [data-view=\"students\"]').textContent.trim()") == 'O‘quvchilar')
            nm = db['newActionDirectorSharedV1']['people'][0]['name']; ck(n + ': ism o‘zgarmagan', nm in pg.inner_text('#view-students'), nm)
            ck(n + ': o‘zbekcha qiymatli variantlar', pg.evaluate("[...document.querySelectorAll('option')].every(o=>!/[А-Яа-я]/.test(o.value))"), pg.evaluate("[...document.querySelectorAll('option')].filter(o=>/[А-Яа-я]/.test(o.value)).map(o=>o.value).slice(0,5)"))
            t = pg.evaluate("""()=>{const T=s=>NAI18n.t(s);return [T('28-dekabr, dushanba'),T('dekabr, 2026'),T('5 ta guruh'),T('Aliyeva Malika · Keldi'),T('Mening shaxsiy izohim bor edi')]}"""); print('   ', t)
            ck(n + ': noma’lum matn o‘z holicha', t[4] == 'Mening shaxsiy izohim bor edi' and t[3].startswith('Aliyeva Malika'), t)
        pg.context.close()
    br.close()
srv.terminate(); print('\nNATIJA:', 'HAMMASI OK' if not fails else fails); raise SystemExit(bool(fails))
