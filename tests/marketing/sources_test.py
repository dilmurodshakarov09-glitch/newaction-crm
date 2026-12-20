"""Marketing manbalari testi (soxta ma'lumot, haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/marketing/sources_test.py

Qoida (Dilmurod, 2026-12-20): videolardan keladigan lidlar faqat Instagram, Telegram, Telefon manbalaridan;
qolgan manbalar sarafan marketing. Shuning uchun:
 - lid formasidagi «Qaysi video?» qatori faqat shu 3 manba tanlanganda ko'rinadi;
 - boshqa manbali lidga video yozilmaydi;
 - video natijalari (NAVideos.stats / noVideo), direktor «Marketing» bo'limi va marketing paneli faqat shu 3 manba lidlarini hisoblaydi;
 - umumiy Lidlar bo'limi o'zgarmaydi.
NAVideos kodi director/manager/admin/marketing HTMLda 4 ta bir xil nusxa — bir xilligi ham tekshiriladi."""
import json, os, re, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8795
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TODAY = time.strftime('%Y-%m-%d')


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


# --- 4 nusxa bir xil ---
blocks = {}
for f in ['director.html', 'manager.html', 'admin.html', 'marketing.html']:
    s = open(os.path.join(REPO, f), encoding='utf-8').read()
    i = s.index('window.NAVideos=window.NAVideos||(function(){')
    blocks[f] = s[i:s.index('})();', i)]
ck('NAVideos: 4 ta HTMLdagi nusxa bir xil', len(set(blocks.values())) == 1, {k: len(v) for k, v in blocks.items()})


def st(i, name, role, br, ph):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': '900900', 'status': 'Faol', 'v': 1}


def lead(i, src, status='Lidda', video=None, br='26-mikrorayon'):
    x = {'id': i, 'name': 'Lid ' + str(i), 'phone': '+998 90 %03d 00 %02d' % (i, i), 'stage': 0, 'group': 'Kelgan', 'created': TODAY,
         'source': src, 'status': status, 'branch': br, 'creator': 'Test', 'lastNote': ''}
    if video:
        x['videoId'] = video
        x['videoTitle'] = 'Test video'
    return x


LEADS = [lead(1, 'Instagram', 'Faol', 'v1'), lead(2, 'Tavsiya', 'Faol', 'v1'), lead(3, 'Telefon'), lead(4, 'Walked by'),
         lead(5, 'Telegram', 'Sinov darsida', 'v1'), lead(6, 'Chegirma 20%'), lead(7, 'Old student')]


def seed(sid):
    reg = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 01'),
                    st('A-026', 'Test Admin', 'Administrator', '26-mikrorayon', '+998 90 000 00 02'),
                    st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03')], 'history': []}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg,
            'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
            'newActionDirectorLeadsDemoV1': {'leads': LEADS, 'deleted': [], 'sources': ['Walked by', 'Old student'], 'srcHidden': [], 'locks': {}, 'mkDemo': 1},
            'newActionVideoLibV1': {'list': [{'id': 'v1', 'title': 'Test video', 'date': TODAY, 'platforms': ['Instagram']}]},
            'newActionDirectorMarketingDemoV1': {'v': 2, 'campaigns': [], 'demoExpenses': [], 'reports': [], 'activations': {},
                                                 'discountSources': ['Chegirma 20%']},
            'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1}}


def init_js(s, extra=''):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1));%s}catch(e){}})()") % (json.dumps(s), extra)


def page(br, panel, sid, extra=''):
    ctx = br.new_context(viewport={'width': 1400, 'height': 950})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed(sid), extra))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return ctx, pg, errs


PICK_VIS = "()=>{const p=document.querySelector('dialog[open] [data-nav-pick]');return !!p&&!p.hidden&&getComputedStyle(p).display!=='none'&&p.offsetParent!==null}"


def set_src(pg, v):
    pg.evaluate("v=>{const s=document.querySelector('dialog[open] select[name=source]');s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}", v)
    pg.wait_for_timeout(120)


def run_crm(br, panel, sid):
    print('--- ' + panel)
    ctx, pg, errs = page(br, panel, sid)
    s = pg.evaluate("()=>NAVideos.stats(null,null)")
    ck(panel + ': video natijasi faqat 3 manba lidlari (Tavsiya lidi hisoblanmaydi)', s.get('v1', {}).get('leads') == 2 and s['v1'].get('active') == 1 and s['v1'].get('trial') == 2, s)
    nv = pg.evaluate("()=>NAVideos.noVideo(null,null)")
    ck(panel + ': «video belgilanmagan» faqat 3 manba lidlari (Telefon=1)', nv == 1, nv)
    # yangi lid formasi
    pg.evaluate("()=>showDirectorView('leads')")
    pg.wait_for_timeout(500)
    pg.evaluate("()=>document.querySelector('[data-new-lead]')?.click()")
    pg.wait_for_timeout(400)
    ck(panel + ': yangi lid formasi ochildi, «Qaysi video?» qatori qo‘shilgan', pg.locator('dialog[open] [data-nav-pick]').count() == 1)
    ck(panel + ': manba tanlanmaganda «Qaysi video?» yashirin', not pg.evaluate(PICK_VIS))
    for v, vis in [('Instagram', True), ('Tavsiya', False), ('Telegram', True), ('Walked by', False), ('Telefon', True), ('Sayt', False)]:
        set_src(pg, v)
        ck(f'{panel}: manba {v} → «Qaysi video?» {"ko‘rinadi" if vis else "yashirin"}', pg.evaluate(PICK_VIS) == vis)
    # video tanlab, keyin manbani Tavsiya qilsa — video yozilmaydi
    set_src(pg, 'Instagram')
    pg.evaluate("()=>{const r=document.querySelector('dialog[open] input[name=naVideo][value=v1]');r.checked=true}")
    set_src(pg, 'Tavsiya')
    r = pg.evaluate("()=>{const d=document.querySelector('dialog[open]');const a={source:'Tavsiya',videoId:'old',videoTitle:'x'};NAVideos.apply(a,d);const b={source:'Instagram'};NAVideos.apply(b,d);return [a,b]}")
    ck(panel + ': Tavsiya manbali lidga video yozilmaydi (eskisi ham olib tashlanadi)', 'videoId' not in r[0] and 'videoTitle' not in r[0], r[0])
    set_src(pg, 'Instagram')
    r = pg.evaluate("()=>{const d=document.querySelector('dialog[open]');const b={source:'Instagram'};NAVideos.apply(b,d);return b}")
    ck(panel + ': Instagram manbali lidga tanlangan video yoziladi', r.get('videoId') == 'v1', r)
    pg.evaluate("()=>document.querySelector('dialog[open]').close()")
    # umumiy lidlar o'zgarmaydi: hamma lid saqlangan
    n = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionDirectorLeadsDemoV1')).leads.length")
    ck(panel + ': umumiy lidlar ro‘yxati o‘zgarmadi (7 ta)', n == 7, n)
    if panel == 'director':
        pg.evaluate("()=>document.querySelector('nav a[data-view=marketing]')?.click()")
        pg.wait_for_timeout(600)
        t = pg.evaluate("()=>document.querySelector('#view-marketing .mk-src')?.textContent||''")
        ck('director Marketing: hisoblanadigan manbalar faqat Instagram/Telegram/Telefon', 'Instagram' in t and 'Telegram' in t and 'Telefon' in t and 'Chegirma' not in t, t)
        k = pg.evaluate("()=>[...document.querySelectorAll('#view-marketing .mk-kpis article')].map(a=>a.textContent.replace(/\\s+/g,' ').trim())")
        lk = [x for x in k if 'Lidlar' in x]
        ck('director Marketing: Lidlar = 3 (Instagram 1, Telegram 1, Telefon 1)', bool(lk) and re.search(r'Lidlar\s*3\s*Instagram 1 · Telegram 1 · Telefon 1$', lk[0]) is not None, k)
        ck('director Marketing: «＋ Manba qo‘shish» tugmasi yo‘q', pg.locator('#view-marketing [data-mk-newsrc]').count() == 0)
    ck(panel + ': JS xato yo‘q', not errs, errs)
    ctx.close()


def run_marketing(br):
    print('--- marketing')
    ctx, pg, errs = page(br, 'marketing', 'D-001', "sessionStorage.setItem('naMarketingManagerDemoSession','1');")
    s = pg.evaluate("()=>NAVideos.stats(null,null)")
    ck('marketing: video natijasi faqat 3 manba lidlari', s.get('v1', {}).get('leads') == 2, s)
    names = pg.evaluate("()=>[...document.querySelectorAll('#lead-source-overview .src-card .src-top b')].map(b=>b.textContent)")
    ck('marketing: kelish manbalari kartasida faqat 3 manba', names == ['Instagram', 'Telegram', 'Telefon'], names)
    tot = pg.evaluate("()=>document.querySelector('#lead-source-overview .lead-source-total b')?.textContent")
    ck('marketing: joriy oy lidlari = 3', tot == '3', tot)
    ck('marketing: JS xato yo‘q', not errs, errs)
    ctx.close()


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        run_crm(br, 'director', 'D-001')
        run_crm(br, 'manager', 'FM-026')
        run_crm(br, 'admin', 'A-026')
        run_marketing(br)
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
