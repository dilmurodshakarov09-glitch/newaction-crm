"""Filial menejeri paneli: «Marketing» bo'limi faqat 21-mikrorayon menejeriga (soxta ma'lumot, haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/marketing/manager_marketing_test.py

Dilmurod (2026-12-21): «Marketing bo'limini faqat 21-mikrorayon filial menejeri paneliga ham chiqarib ber. Director dagi barcha
vakolatlarni ber». Tekshiriladi:
 - manager.html dagi marketing kodi director.html bilan bir xil (tools/gen_marketing_manager.py --check);
 - 21-mikrorayon menejeri: menyuda «Marketing» (Sozlamalardan oldin), bo'lim ochiladi, hamma tablar (umumiy, kontent reja,
   «Videolar va AI skript», video kutubxona), kontent rejada videoni qabul qilish va joylash ishlaydi, tarixda «Menejer»;
 - (2027-01-02, «Marketing bólimi tóliq … Mr Johnga ham kórinsin») marketing jamoasi Xodimlar ro'yxatida va marketing hisobotlari
   🔔 bildirishnomada ko'rinadi;
 - (2027-01-02, kechroq: «oyligi faqat ko'rish, Davomat bo'limida ish davomati, tahrirlash va parol qo'yish; qo'shish va o'chirish ochilmaydi»)
   🔑 🕘 ✎ bor, 🗑 yo'q; rol, lavozim, filial qulf; Davomatda ko'rinadi va tuzatiladi; FIX faqat ko'rinadi. Server qismi: tests/db/mk_manager_staff_test.py,
   tests/staff/create_staff_edge_test.mjs;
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
                st('MOB-1', 'Test Mobilograf', 'Marketing xodimi', 'Markaz', '+998 90 000 00 09', pos='Mobilograf'),
                st('MK-BF', 'Test Yuz', 'Marketing xodimi', 'Markaz', '+998 90 000 00 31', pos='Brandface'),
                st('MK-MM', 'Test Marketolog', 'Marketing menejer', 'Markaz', '+998 90 000 00 32'),
                st('MK-OLD', 'Eski Mobilograf', 'Marketing xodimi', 'Markaz', '+998 90 000 00 33', status='O‘chirilgan', pos='Mobilograf'),
                st('T-021', 'Test Ustoz', 'O‘qituvchi', '21-mikrorayon', '+998 90 000 00 41'),
                st('T-026', 'Boshqa Ustoz', 'O‘qituvchi', '26-mikrorayon', '+998 90 000 00 42')], 'history': []}
MKT = ['Test Mobilograf', 'Test Yuz', 'Test Marketolog']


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
         'newActionDirectorMarketingDemoV1': {'v': 2, 'campaigns': [], 'demoExpenses': [], 'activations': {}, 'discountSources': [], 'reports': [
             {'id': 'rep1', 'type': 'monthly', 'name': 'Test Marketolog', 'role': 'Marketing menejer', 'branch': 'Markaz', 'period': '2027-01',
              'month': '2027-01', 'submitted': '2027-01-02', 'status': 'Tasdiq kutilmoqda'}]},
         'newActionPayrollDemoV1': {'staff': {'Mobilograf': {'fixed': 4100000}, 'Brandface': {'fixed': 3200000}}, 'managerRates': {}, 'approvals': []},
         'newActionEmployeeRoadmapDemoV1': {'assignments': {'marketing|Mobilograf': {'fix': 4100000}, 'rates|marketing': {'list': [{'grade': 'A', 'rate': 3000000}]}}, 'tasks': [], 'rm2Seeded': 1},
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


STAFF = """()=>{document.querySelector('nav [data-manager-view=staff]').click();
 return {sub:document.querySelector('#view-staff .sx2-head p').textContent,cards:[...document.querySelectorAll('#st-cards strong')].map(x=>x.textContent),
  rows:[...document.querySelectorAll('#st-body tr')].map(tr=>({n:tr.querySelector('b')?.textContent,t:tr.textContent,b:[...tr.querySelectorAll('button')].map(x=>x.title||x.textContent),pin:tr.querySelector('.sx2-pin')?.textContent})),
  can:['MOB-1','MK-BF','MK-MM'].map(i=>NA_STAFF_ACT.can(i))}}"""
BELL = """()=>{document.querySelector('#manager-notifications,#director-notifications').click();const d=document.querySelector('dialog.bd-dlg[open]');
 const o=[...d.querySelectorAll('[data-mk]')].map(x=>x.textContent);return o}"""


def no_team(pg, label):
    s = pg.evaluate(STAFF)
    ck(f'{label}: Xodimlarda marketing jamoasi yo‘q', not [x for x in s['rows'] if x['n'] in MKT] and 'arketing' not in s['sub'], s)
    bell = pg.evaluate("()=>{const b=document.querySelector('#manager-notifications');if(!b)return [];b.click();const d=document.querySelector('dialog.bd-dlg[open]');const o=d?[...d.querySelectorAll('[data-mk]')].map(x=>x.textContent):[];d&&d.close();return o}")
    ck(f'{label}: bildirishnomada marketing yo‘q', bell == [], bell)


ATT = """()=>{showDirectorView('attendance');return [...document.querySelectorAll('#at-body tr')].map(tr=>({n:tr.querySelector('.at-name')?.textContent,t:tr.textContent,b:[...tr.querySelectorAll('button.sx2-ico')].map(x=>x.title)}))}"""
RMV = """()=>{showDirectorView('employeeRoadmap');return [...document.querySelectorAll('#rm-role [data-r]')].map(b=>b.dataset.r)}"""


def fix(pg):
    if pg.evaluate("()=>{showDirectorView('finance');const b=document.querySelector('[data-fin-tab=payroll]');if(!b||!b.offsetParent)return 0;b.click();return 1}"):
        pg.wait_for_timeout(500)
    return pg.evaluate("()=>document.querySelector('#view-finance [data-mk-fix]')?.closest('section').textContent||''")


def no_access(pg, label):
    a = pg.evaluate(ATT)
    ck(f'{label}: Davomatda marketing xodimi yo‘q', not [x for x in a if x['n'] in MKT], a)
    ck(f'{label}: Roadmapda «Marketing xodimlari» yo‘q', 'marketing' not in pg.evaluate(RMV))
    ck(f'{label}: «Joriy ish haqi»da marketing FIX yo‘q', not fix(pg))


def no_marketing(br, panel, sid, label, cloud=None):
    ctx, pg, errs = open_page(br, panel, sid, cloud, wait=4000)
    s = pg.evaluate(STATE)
    ck(f'{label}: menyuda «Marketing» yo‘q, bo‘lim va marketing kodi ishga tushmagan',
       not s['link'] and not s['view'] and s['cp'] == 'undefined' and s['ed'] == 'undefined' and s['ai'] == 'undefined' and s['injected'] == 0, s)
    no_team(pg, label)
    no_access(pg, label)
    ck(f'{label}: marketing xodimini tahrirlash/parol yo‘q', pg.evaluate("()=>{NA_STAFF_ACT.edit('MOB-1');NA_STAFF_ACT.pw('MK-BF');return ['MOB-1','MK-BF','MK-MM'].some(i=>NA_STAFF_ACT.can(i))||!!document.querySelector('dialog.sx2-dialog[open]')}") is False)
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
        # marketing jamoasi: Xodimlarda ko'rinadi, lekin faqat ko'rish
        s = pg.evaluate(STAFF)
        names = [x['n'] for x in s['rows']]
        ck('21 menejer: Xodimlarda o‘z filiali + marketing jamoasi (o‘chirilgan va boshqa filialniki yo‘q)',
           sorted(names) == sorted(['Test Jon', 'Test Admin', 'Test Ustoz'] + MKT) and 'marketing jamoasi' in s['sub'] and s['cards'][0] == '6', s)
        mk = [x for x in s['rows'] if x['n'] in MKT]
        ck('21 menejer: marketing xodimida lavozim, telefon va «Markaz» bor', len(mk) == 3 and all('Markaz' in x['t'] and '+998 90 000 00' in x['t'] for x in mk) and 'Brandface' in ''.join(x['t'] for x in mk), mk)
        ck('21 menejer: marketing xodimida 🔑 🕘 ✎ bor, 🗑 yo‘q', len(mk) == 3 and all([b.split(' ')[0] for b in x['b'] if b != 'Ko‘rsatish'] == ['Parol', 'Ish', 'Tahrirlash'] for x in mk) and s['can'] == [True] * 3, [mk, s['can']])
        ck('21 menejer: marketing xodimining hozirgi paroli ko‘rsatilmaydi (reestrdagi yuborilmagan paroldan tashqari)', all('900900' not in x['t'] for x in mk), mk)
        own = [x for x in s['rows'] if x['n'] == 'Test Ustoz']
        ck('21 menejer: o‘z xodimlaridagi tugmalar avvalgidek', bool(own) and any('Tahrirlash' in b for b in own[0]['b']), own)
        # tahrirlash: rol, lavozim, filial qulf
        R = "i=>JSON.parse(localStorage.getItem('newActionStaffRegistryV1')).list.find(x=>x.id===i)"
        ed = """()=>{const d=document.querySelector('dialog.sx2-dialog[open]');const f=n=>d.querySelector(`[name=${n}]`);return {role:[...f('role').options].map(o=>o.textContent),pos:[f('position').value,f('position').readOnly],br:[f('branch').value,f('branch').tagName,f('branch').readOnly]}}"""
        for i, role, pos in (('MOB-1', 'Mobilograf', 'Mobilograf'), ('MK-BF', 'Marketing xodimi', 'Brandface'), ('MK-MM', 'Marketing menejer', '')):
            pg.click(f'#st-body [data-st-edit={i}]')
            e = pg.evaluate(ed)
            ck(f'21 menejer: {i} tahrirlashda rol, lavozim va filial qulf', e == {'role': [role], 'pos': [pos, True], 'br': ['Markaz', 'INPUT', True]}, e)
            pg.evaluate("()=>document.querySelector('dialog.sx2-dialog[open] [data-x]').click()")
        pg.click('#st-body [data-st-edit=MK-BF]')
        pg.fill('dialog[open] [name=name]', 'Test Yangi Yuz')
        pg.fill('dialog[open] [name=phone]', '90 000 00 35')
        pg.fill('dialog[open] [name=birth]', '2001-05-06')
        pg.evaluate("()=>{const d=document.querySelector('dialog.sx2-dialog[open]');const p=d.querySelector('[name=position]');p.readOnly=false;p.value='Mobilograf';d.querySelector('[name=branch]').value='21-mikrorayon'}")
        pg.click('dialog[open] footer .primary')
        pg.wait_for_timeout(300)
        x = pg.evaluate(R, 'MK-BF')
        ck('21 menejer: ism, telefon, tug‘ilgan kun saqlandi; lavozim va filial o‘zgarmadi (sahifada almashtirilsa ham)',
           [x['name'], x['phone'], x['birth'], x['role'], x['position'], x['branch'], x['status']] == ['Test Yangi Yuz', '+998 90 000 00 35', '2001-05-06', 'Marketing xodimi', 'Brandface', 'Markaz', 'Faol'], x)
        pg.click('#st-body [data-st-pw=MOB-1]')
        pg.fill('dialog[open] [name=pin]', '135790')
        pg.click('dialog[open] footer .primary')
        pg.wait_for_timeout(300)
        x = pg.evaluate(R, 'MOB-1')
        ck('21 menejer: parol qo‘yadi', x['pin'] == '135790' and x['v'] == 2, x)
        lg = pg.evaluate("()=>document.querySelector('#st-log').textContent")
        ck('21 menejer: «So‘nggi o‘zgarishlar»da marketing tahrirlari, kim qilgani bilan', 'Test Mobilograf uchun yangi parol o‘rnatildi' in lg and 'Test Yangi Yuz ma’lumotlari tahrirlandi' in lg and 'Test Jon' in lg, lg)
        pg.click('#st-add')
        ro = pg.evaluate("()=>[...document.querySelector('dialog.sx2-dialog[open] [name=role]').options].map(o=>o.textContent)")
        ck('21 menejer: «Yangi xodim»da marketing lavozimi yo‘q', ro and not [r for r in ro if 'arketing' in r or r == 'Mobilograf'], ro)
        pg.evaluate("()=>document.querySelector('dialog.sx2-dialog[open] [data-x]').click()")
        # davomat
        a = pg.evaluate(ATT)
        mk = [x for x in a if x['n'] in MKT + ['Test Yangi Yuz']]
        ck('21 menejer: Davomatda o‘z filiali + marketing jamoasi', len(mk) == 3 and len(a) == 6 and all('Markaz' in x['t'] for x in mk), a)
        ck('21 menejer: Davomatda marketing xodimiga o‘z xodimidagi tugmalar', all(x['b'] == ['Vaqtni kiritish / tuzatish', 'Ish jadvali'] for x in mk), mk)
        pg.click('#at-body [data-at-edit=MOB-1]')
        pg.fill('dialog[open] [name=in1]', '09:10')
        pg.fill('dialog[open] [name=reason]', 'Sinov sababi')
        pg.click('dialog[open] footer .primary')
        pg.wait_for_timeout(300)
        a = pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('newActionAttendanceV2'));return [Object.entries(s.records).filter(x=>x[0].startsWith('MOB-1|')).map(x=>x[1].in1),document.querySelector('#at-history').textContent,document.querySelector('#at-body').textContent]}")
        ck('21 menejer: vaqt saqlandi, tuzatishlar tarixida ko‘rinadi', a[0] == ['09:10'] and 'Test Mobilograf' in a[1] and '09:10' in a[2], a)
        pg.click('#at-body [data-at-person=MOB-1]')
        ck('21 menejer: oylik davomat oynasi', 'Test Mobilograf' in pg.inner_text('dialog[open]'))
        pg.evaluate("()=>document.querySelector('dialog.sx2-dialog[open] [data-x]').click()")
        # oylik: faqat ko'rish
        ck('21 menejer: Roadmapda «Marketing xodimlari»', pg.evaluate(RMV) == ['teacher', 'supporter', 'admin', 'marketing'])
        pg.click('#rm-role [data-r=marketing]')
        t = pg.inner_text('#view-employeeRoadmap')
        pg.click('[data-rmtab=grades]')
        ck('21 menejer: Roadmapda FIX ko‘rinadi, o‘zgartirish tugmasi va katagi yo‘q', '4 100 000' in t.replace('\u00a0', ' ').replace(',', ' ') and 'Test Mobilograf' in t and pg.locator('#view-employeeRoadmap [data-rmcat],#view-employeeRoadmap [data-rmtasks],#view-employeeRoadmap [data-rate],#view-employeeRoadmap [data-save-rates]').count() == 0, t)
        t = fix(pg)
        ck('21 menejer: «Joriy ish haqi»da marketing FIX va kimligi', 'Mobilograf' in t and 'Test Mobilograf' in t and 'Test Yangi Yuz' in t and '4 100 000' in t.replace('\u00a0', ' ').replace(',', ' ') and 'Ulushni pastda' not in t, t)
        ck('21 menejer: oylikda kiritish katagi/saqlash yo‘q', pg.evaluate("()=>{const s=document.querySelector('#view-finance [data-mk-fix]').closest('section');return s.querySelectorAll('input,button,select').length+document.querySelectorAll('#fp-save-rate,#fp-save-admin-kpi,#fin-body [data-manager-band]').length}") == 0)
        pg.evaluate("()=>{const r=document.querySelector('#st-role');r.value='Marketing xodimi';r.dispatchEvent(new Event('change',{bubbles:true}))}")
        ck('21 menejer: Lavozim «Marketing xodimi» bo‘yicha saralanadi', sorted(x['n'] for x in pg.evaluate(STAFF)['rows']) == ['Test Mobilograf', 'Test Yangi Yuz'])
        # bildirishnoma: direktordagi marketing qismi bilan bir xil, bosilsa Marketing ochiladi
        mine = pg.evaluate(BELL)
        ck('21 menejer: 🔔 da «Oylik hisobot tasdiqlashni kutmoqda»', any('Oylik hisobot tasdiqlashni kutmoqda' in x for x in mine), mine)
        if mine:
            pg.evaluate("()=>document.querySelector('dialog.bd-dlg [data-mk]').click()")
            pg.wait_for_timeout(400)
            ck('21 menejer: bildirishnoma bosilsa Marketing ochiladi', pg.evaluate("()=>document.querySelector('#view-marketing').classList.contains('active')&&!document.querySelector('dialog[open]')") is True)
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
        theirs = pg.evaluate(BELL)
        ck('🔔 marketing qatorlari direktor va 21 menejerda bir xil', theirs == mine and len(theirs) >= 1, [theirs, mine])
        ck('direktor: JS xato yo‘q', not errs, errs)
        ctx.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
