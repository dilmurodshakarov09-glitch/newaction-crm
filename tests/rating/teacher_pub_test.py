"""O'qituvchi panelidagi xodimlar reytingi testi (soxta ma'lumot, haqiqiy Supabase'ga ulanmaydi).
Ishga tushirish:  python3 tests/rating/teacher_pub_test.py
1) director/manager reyting hisobini newActionStaffRatingPubV1 ga yozadi (manager faqat o'z filiali qatorlarini);
2) yozilgan ball director jadvalidagi ball bilan bir xil; 3) teacher.html «Reyting → Xodimlar» shu ballarni ko'rsatadi
(oldingi eski nusxadagidek 0 emas)."""
import json, os, re, subprocess, time
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8794
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
FIRST = time.strftime('%Y-%m-') + '01'


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def st(i, name, role, br, ph, pin='9001'):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1}


REG = {'list': [st('FM-026', 'Test Menejer', 'Filial menejeri', '26-mikrorayon', '+998 90 000 00 01'),
                st('D-001', 'Test Direktor', 'Direktor', 'Markaz', '+998 90 000 00 03'),
                st('T-1', 'Indira hoca', 'O‘qituvchi', '26-mikrorayon', '+998 90 706 24 21', '1110'),
                st('T-2', 'Miss Gulxatisha', 'O‘qituvchi', '21-mikrorayon', '+998 90 706 24 22'),
                st('A-1', 'Gulparshin admin', 'Administrator', '26-mikrorayon', '+998 90 706 24 23'),
                st('S-1', 'Miss Shaxnaz', 'Supporter', '26-mikrorayon', '+998 90 706 24 24')], 'history': []}
G = [{'days': ['tue', 'thu', 'sat'], 'name': 'A 169.1', 'room': '4-xona', 'time': '10:30', 'price': 480000, 'branch': '26-mikrorayon',
      'course': 'A1', 'status': 'Faol', 'teacher': 'Indira hoca', 'teacherId': 'T-1', 'capacity': 12, 'direction': 'Turk tili', 'startDate': FIRST, 'endDate': '2027-10-06'}]
SHARED = {'groups': G, 'people': [{'id': 'p%d' % i, 'name': 'Oquvchi %d' % i} for i in range(30)],
          'enrollments': [{'id': 'e%d' % i, 'group': 'A 169.1', 'joined': FIRST, 'status': 'Faol', 'personId': 'p%d' % i, 'balance': 0, 'marks': {}} for i in range(30)],
          'events': [], 'marketingShares': {}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "if(seed.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


def page(br, panel, seed, mobile=False):
    ctx = br.new_context(viewport={'width': 390, 'height': 844} if mobile else {'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2500)
    return pg


PUBJS = "()=>JSON.parse(localStorage.getItem('newActionStaffRatingPubV1')||'null')"


def publish(pg):
    pg.evaluate("()=>document.dispatchEvent(new CustomEvent('director:data-changed'))")
    pg.wait_for_timeout(2500)
    return pg.evaluate(PUBJS)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        base = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': REG, 'newActionDirectorSharedV1': SHARED}
        # --- director
        d = page(br, 'director', {**base, 'newActionAuthSessionV1': {'staffId': 'D-001', 'v': 1, 'at': 1}})
        pub = publish(d)
        ck('director: tayyor reyting yozildi', bool(pub and pub.get('months')), pub)
        cur = pub['cur'] if pub else ''
        rows = (pub or {}).get('months', {}).get(cur, {}).get('rows', {})
        ck('director: barcha filial xodimlari bor', set(rows) == {'T-1', 'T-2', 'A-1', 'S-1'}, list(rows))
        t1 = rows.get('T-1', {})
        ck('director: o‘qituvchi bali 0 emas (faol o‘quvchilar va boshqa qismlar)', (t1.get('base') or 0) > 0 and len(t1.get('parts', [])) == 5, t1)
        d.evaluate("()=>showDirectorView('rating')")
        d.wait_for_timeout(800)
        row = d.locator('#view-rating tr, #view-rating article', has_text='Indira hoca').first.inner_text()
        nums = [int(x) for x in re.findall(r'\b\d{1,3}\b', row)]
        ck('director: jadvaldagi ball nashr bilan bir xil', (t1.get('base', 0) + t1.get('cert', 0)) in nums, (row, t1.get('base')))
        ck('director: JS xato yo‘q', not d.errs, d.errs)
        d.context.close()
        # --- manager faqat o'z filialini yozadi, boshqasini o'chirmaydi
        old = {'v': 1, 'cur': cur, 'months': {cur: {'rows': {'T-2': {'name': 'Miss Gulxatisha', 'role': 'O‘qituvchi', 'branch': '21-mikrorayon', 'parts': [20, 30, 10, 20, 12], 'base': 92, 'cert': 0, 'crit': [], 'ev': []}}}}}
        m = page(br, 'manager', {**base, 'newActionAuthSessionV1': {'staffId': 'FM-026', 'v': 1, 'at': 1}, 'newActionStaffRatingPubV1': old})
        pub2 = publish(m)
        r2 = (pub2 or {}).get('months', {}).get(cur, {}).get('rows', {})
        ck('manager: o‘z filiali qatorlari yozildi', 'T-1' in r2 and 'A-1' in r2, list(r2))
        ck('manager: boshqa filial qatori tegilmadi', r2.get('T-2', {}).get('base') == 92, r2.get('T-2'))
        ck('manager: JS xato yo‘q', not m.errs, m.errs)
        m.context.close()
        # --- teacher.html
        t = page(br, 'teacher', {**base, 'newActionStaffRatingPubV1': pub}, mobile=True)
        if t.locator('input[name=phone]').count() and t.locator('input[name=phone]').first.is_visible():
            t.fill('input[name=phone]', '90 706 24 21')
            t.fill('input[name=pin]', '1110')
            t.locator('button:visible:has-text("Kirish")').first.click()
            t.wait_for_timeout(3000)
        t.locator('button[data-view=more]').click()
        t.wait_for_timeout(500)
        t.locator('[data-go=rank]').first.click()
        t.wait_for_timeout(500)
        t.locator('[data-tab="rank:staff"]').first.click()
        t.wait_for_timeout(800)
        txt = t.locator('#sp-view').inner_text()
        exp = str(t1.get('base', 0) + t1.get('cert', 0))
        card = t.locator('.nr-card.me').first.inner_text() if t.locator('.nr-card.me').count() else ''
        ck('teacher: o‘z kartasi «siz» bilan, ball direktor hisobidagidek', 'Indira hoca' in card and exp in card, (card, exp))
        ck('teacher: boshqa filial xodimi ham ko‘rinadi (umumiy reyting)', 'Miss Gulxatisha' in txt, txt[:400])
        ck('teacher: JS xato yo‘q', not t.errs, t.errs)
        t.context.close()
        # nashr yo'q bo'lsa — tushuntiruvchi matn
        t = page(br, 'teacher', base, mobile=True)
        if t.locator('input[name=phone]').count() and t.locator('input[name=phone]').first.is_visible():
            t.fill('input[name=phone]', '90 706 24 21')
            t.fill('input[name=pin]', '1110')
            t.locator('button:visible:has-text("Kirish")').first.click()
            t.wait_for_timeout(3000)
        t.locator('button[data-view=more]').click(); t.wait_for_timeout(400)
        t.locator('[data-go=rank]').first.click(); t.wait_for_timeout(400)
        t.locator('[data-tab="rank:staff"]').first.click(); t.wait_for_timeout(500)
        ck('teacher: nashr yo‘q bo‘lsa izoh chiqadi', 'hali hisoblanmagan' in t.locator('#sp-view').inner_text())
        t.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
