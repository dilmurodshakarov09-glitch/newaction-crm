"""10 ballik «Ball» va «Modul bali» — yanvar 2027 (soxta soat) da o'qituvchi, o'quvchi, direktor/menejer/admin ekranlari. Soxta ma'lumot.
python3 tests/rating/ball10_ui_test.py   (SHOTS=papka — rasmlar)"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PORT = 8817
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
fails = []; NOW = '2027-01-15T12:00:00+05:00'; SHOT = os.environ.get('SHOTS')
def ck(n, c, e=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(e)[:700]); c or fails.append(n)
g = lambda n, c, d='Ingliz tili', **k: {'days': ['mon', 'wed', 'fri'], 'name': n, 'room': '1-xona', 'time': '08:00', 'duration': 60, 'price': 480000, 'branch': '21-mikrorayon', 'course': c, 'status': 'Faol',
                                    'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': d, 'startDate': '2026-11-01', 'endDate': '2027-10-06', **k}
st = lambda i, n, r, ph, br, pin: {'id': i, 'name': n, 'role': r, 'position': r, 'phone': ph, 'branch': br, 'pin': pin, 'status': 'Faol', 'v': 1, 'directions': ['Ingliz tili', 'Kids', 'Rus tili', 'Turk tili']}
def part(group, mod, p, vals, day, **k):   # vals: G,E,S,L,R,W
    return [{'id': f'{group}{mod}{p}{s}{day}', 'group': group, 'mod': mod, 'sec': f'{s} {p}', 'n': 1, 'score': v, 'max': 10 if s == 'Exercises' else 5, 'first': True, 'at': day + 'T10:00:00Z', 'month': day[:7], **k}
            for s, v in zip(['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing'], vals) if v is not None]
E = lambda gr, d, t: {'id': gr + d, 'type': 'group-module', 'group': gr, 'lessonDate': d, 'date': d, 'topic': t, 'at': d + 'T04:00:00Z', 'actor': 'Test Ustoz'}
MK = {'2027-01-04': 'present', '2027-01-06': 'present', '2027-01-08': 'present', '2026-12-21': 'present'}
def data():
    groups = [g('EL', 'Elementary', module='3-modul', part='c/d', exams=[{'id': 'x1', 'name': 'Unit', 'date': '2027-01-08', 'duration': 60, 'max': 100, 'pass': 60, 'parts': {'Grammar': 100}}]),
              g('TB', 'Multilevel Turbo', level='Elementary', module='5-modul', part='a/b'), g('IE', 'IELTS', module='Essay'), g('KD', 'Go Getter 1', 'Kids', book='Go Getter', klevel=1, kmod=2)]
    ppl = [{'id': 'p1', 'name': 'Oquvchi Bir', 'phone': '+998 90 111 22 33', 'pin': '1234'}, {'id': 'p2', 'name': 'Oquvchi Ikki', 'phone': '+998 90 111 22 34', 'pin': '1234'}]
    enr = [{'id': f'e{p}{x["name"]}', 'group': x['name'], 'joined': '2026-11-01', 'status': 'Faol', 'personId': p, 'balance': 0, 'marks': dict(MK)} for p, x in [('p1', groups[0]), ('p2', groups[0]), ('p1', groups[1]), ('p2', groups[2]), ('p2', groups[3])]]
    ev = [E('EL', '2026-12-21', '2 a/b'), E('EL', '2027-01-04', '3 a/b'), E('EL', '2027-01-06', '3 c/d'), E('TB', '2027-01-04', 'Elementary · 5 a/b'), E('IE', '2027-01-04', 'Essay'), E('IE', '2027-01-06', 'Essay 2'), E('KD', '2027-01-04', '2-modul')]
    # EL: 3 a/b 31 → 9 (kech, 9-yanvarda ishlangan bo'lsa ham dars sanasida); 3 c/d Grammar'siz 27/30 → 31,5 → 9; 2 a/b dekabrda 10 (2 ball), yanvarda +10 → 20 (5) → farqi 3; imtihon kuni 8. Jami 29
    a1 = part('EL', 3, 1, [5, 9, 4, 4, 5, 4], '2027-01-09') + part('EL', 3, 2, [None, 9, 5, 4, 5, 4], '2027-01-06') + part('EL', 2, 1, [5, None, None, None, 5, None], '2026-12-21') + part('EL', 2, 1, [None, 10, None, None, None, None], '2027-01-12') \
        + part('TB', 5, 1, [5, 10, 5, 5, 5, 5], '2027-01-04', lv=1)
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': {'list': [st('FM', 'Test Menejer', 'Filial menejeri', '+998 90 000 00 01', '21-mikrorayon', '9007'), st('AD', 'Test Admin', 'Administrator', '+998 90 000 00 02', '21-mikrorayon', '9008'),
                st('DR', 'Test Direktor', 'Direktor', '+998 90 000 00 03', 'Markaz', '9009'), st('T-1', 'Test Ustoz', 'O‘qituvchi', '+998 90 706 24 21', '21-mikrorayon', '1110')], 'history': []},
            'newActionDirectorSharedV1': {'groups': groups, 'people': ppl, 'enrollments': enr, 'events': ev, 'marketingShares': {}}, 'newActionStudentAppV1': {'v10': 1, 'u': {'p1': {'attempts': a1}}},
            'newActionStudentOutcomesV1': {'examRating': [{'examId': 'x1', 'studentId': 'p1', 'group': 'EL', 'date': '2027-01-08', 'pts': 8}, {'id': 'L|IE|p2|2026-12-21', 'lesson': True, 'studentId': 'p2', 'group': 'IE', 'date': '2026-12-21', 'pts': 30}]},
            'newActionKidsV1': {'daily': {'p2': {'2026-12-21': 33}}}}
def page(br, panel, size, sess=None, staff=None):
    s = data(); pg = br.new_context(viewport={'width': size[0], 'height': size[1]}).new_page(); pg.errs = []
    pg.clock.install(time=NOW); pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    if staff: s['newActionAuthSessionV1'] = {'staffId': staff, 'v': 1, 'at': 1}
    pg.add_init_script("(()=>{const s=%s;try{if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}if(s.newActionAuthSessionV1)sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(s.newActionAuthSessionV1));%s}catch(e){}})()" % (json.dumps(s), f"sessionStorage.setItem('naStudentSession','{sess}')" if sess else ''))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html'); pg.wait_for_timeout(2300); return pg
def shot(pg, n):
    if SHOT: pg.screenshot(path=f'{SHOT}/{n}.png', full_page=True)
ROW = "p=>[...document.querySelectorAll('[data-ballrow=\"'+p+'\"] td')].map(x=>x.innerText.trim())"
tab = lambda pg, t: (pg.locator(f'[data-gtab="{t}"]').first.click(), pg.wait_for_timeout(300))
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        pg = page(br, 'teacher', (1200, 900)); pg.fill('input[name=phone]', '90 706 24 21'); pg.fill('input[name=pin]', '1110'); pg.locator('button:visible:has-text("Kirish")').first.click(); pg.wait_for_timeout(1500)
        grp = lambda n: (pg.locator('button[data-view=groups]').click(), pg.wait_for_timeout(300), pg.locator(f'[data-group="{n}"]').first.click(), pg.wait_for_timeout(300))
        grp('EL'); tabs = pg.locator('[data-gtab]').all_inner_texts(); ck('Elementary: «Ball» va «Modul bali» bor, «Reyting ballari» yo‘q', 'Ball' in tabs and 'Modul bali' in tabs and 'Reyting ballari' not in tabs, tabs)
        tab(pg, 'Ball'); r = pg.evaluate(ROW, 'p1'); hd = [x.split('\n')[0] for x in pg.locator('[data-balltb] thead th').all_inner_texts()]
        ck('Elementary: ballar dars sanasida, oldingi dars «Boshqa»da, jami 29', dict(zip(hd, r)).get('4') == '9' and dict(zip(hd, r)).get('6') == '9' and dict(zip(hd, r)).get('8') == '8' and dict(zip([h.lower() for h in hd], r)).get('boshqa') == '3' and r[-1] == '29', (hd, r))
        ck('ball qo‘lda kiritilmaydi, imtihon kuni 0–10', pg.locator('[data-ballbox] input').count() == 0 and pg.get_attribute('input[data-er] >> nth=0', 'data-max') == '10')
        i = pg.locator('input[data-er$="|p2"]'); i.click(); pg.keyboard.type('11'); ck('imtihon kuni 11 yozilmaydi', i.input_value() == '1', i.input_value()); i.fill('10'); pg.click('[data-ersave]'); pg.wait_for_timeout(300)
        ck('imtihon kuni 10 saqlandi, jadvalda', pg.evaluate(ROW, 'p2')[-1] == '10', pg.evaluate(ROW, 'p2')); shot(pg, 't_el_ball')
        pg.click('[data-ballbox] [data-avm="-1"]'); pg.wait_for_timeout(300); ck('dekabr — eski tizim (10)', pg.evaluate(ROW, 'p1')[-1] == '10' and 'eski tizim' in pg.inner_text('[data-ballbox]'), pg.evaluate(ROW, 'p1')); pg.click('[data-ballbox] [data-avm="0"]')
        tab(pg, 'Modul bali'); ck('Modul bali: skill jadvali 58/70', '58' in pg.inner_text('.tc-tbl') and pg.locator('[data-er]').count() == 0, pg.inner_text('.tc-tbl')); shot(pg, 't_el_mod')
        tab(pg, 'Jurnal'); pg.locator('[data-jrt=pts]').click(); pg.wait_for_timeout(300); ck('Jurnal: Ball jadvali, jami 29', pg.evaluate(ROW, 'p1')[-1] == '29' and '29' in pg.inner_text('.jr-left'), pg.evaluate(ROW, 'p1'))
        grp('TB'); tab(pg, 'Ball'); r = pg.evaluate(ROW, 'p1'); ck('Turbo: 10 → 5', r[-1] == '5', r)
        grp('IE'); tabs = pg.locator('[data-gtab]').all_inner_texts(); ck('IELTS: faqat «Ball»', 'Ball' in tabs and 'Modul bali' not in tabs, tabs); tab(pg, 'Ball')
        i = pg.locator('input[data-av="p2|2027-01-04"]'); i.click(); pg.keyboard.type('12'); ck('IELTS: 12 yozilmaydi', i.input_value() == '1'); i.fill('9'); pg.click('[data-avsave]'); pg.wait_for_timeout(300); ck('IELTS: 9 saqlandi', 'Har darsda 0–10' in pg.inner_text('[data-avbox]') and pg.locator('[data-avbox] tbody b').last.inner_text() == '9')
        pg.click('[data-avm="-1"]'); pg.wait_for_timeout(300); ck('IELTS dekabr: 0–35, 30 turibdi', 'Har darsda 0–35' in pg.inner_text('[data-avbox]') and pg.locator('input[data-av="p2|2026-12-21"]').input_value() == '30')
        grp('KD'); tab(pg, 'Ball'); i = pg.locator('input[data-kd="p2|2027-01-04"]'); i.click(); pg.keyboard.type('35'); ck('Kids: 35 yozilmaydi', i.input_value() == '3'); i.fill('10'); pg.click('[data-kdsave]'); pg.wait_for_timeout(300)
        ck('Kids: 10 saqlandi, dekabr 33 o‘zgarmadi', pg.evaluate("()=>JSON.parse(localStorage.newActionKidsV1).daily.p2") == {'2026-12-21': 33, '2027-01-04': 10}, pg.evaluate("()=>localStorage.newActionKidsV1")); shot(pg, 't_kd')
        ck('o‘qituvchi: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        for w in (390, 1300):
            pg = page(br, 'student', (w, 850), 'p1'); nav = lambda p: (pg.evaluate("p=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.appendChild(b);b.click();b.remove()}", p), pg.wait_for_timeout(300))
            nav('results'); ck(f'o‘quvchi {w}: Natijalarim — jami 29, dars kunlari', pg.inner_text('[data-myball=EL] [data-myball-sum]') == '29 ball' and '9' in pg.inner_text('[data-myball=EL] [data-ball-day="2027-01-04"]') and pg.inner_text('[data-myball=TB] [data-myball-sum]') == '5 ball', pg.inner_text('#v')[:1500])
            ck(f'o‘quvchi {w}: Modul bali jadvali', 'Modul bali' in pg.inner_text('#v')); shot(pg, f's_{w}')
            r = pg.evaluate("()=>[__naStuT.ptsFirst('p1','EL','2027-01'),__naStuT.ptsFirst('p1','TB','2027-01'),__naStuT.ptsFirst('p1','EL','2026-12')]"); ck(f'o‘quvchi {w}: reyting 29 / 5, dekabr 10', r == [29, 5, 10], r)
            nav('group'); pg.locator('[data-act=gt][data-k=krank]').click(); pg.wait_for_timeout(300); ck(f'o‘quvchi {w}: Mening guruhim — Ball', '29' in pg.inner_text('#v') and '10 ballikda' in pg.inner_text('#v'), pg.inner_text('#v')[-600:]); nav('rank'); nav('exams')
            ck(f'o‘quvchi {w}: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        for panel, sid in [('director', 'DR'), ('manager', 'FM'), ('admin', 'AD')]:
            pg = page(br, panel, (1400, 900), None, sid)
            def op(n, t='rating'): pg.evaluate("n=>{document.dispatchEvent(new CustomEvent('director:group-open',{detail:{name:n,branch:'21-mikrorayon'}}));showDirectorView('groupProfile')}", n); pg.wait_for_timeout(300); pg.evaluate("t=>document.querySelector('#view-groupProfile [data-tab='+t+']').click()", t); pg.wait_for_timeout(300)
            op('EL'); R = lambda p: pg.inner_text(f'[data-rating-pid={p}]').split(); ck(panel + ': Elementary — 29', pg.inner_text('[data-rating-pid=p1] [data-rating-total]') == '29', R('p1'))
            c = pg.evaluate("()=>{const h=[...document.querySelectorAll('.gp-rating-table thead th')].map(x=>x.firstChild.textContent.trim());return Object.fromEntries([...document.querySelector('[data-rating-pid=p1]').cells].map((c,i)=>[h[i],c.querySelector('.gp-daily-score')?.textContent]).filter(x=>x[1]))}"); ck(panel + ': kunlar', c == {'4 yan': '9', '6 yan': '9', '8 yan': '8', '12 yan': '3'}, c); shot(pg, 'd_' + panel)
            ck(panel + ': ro‘yxatdagi ball', pg.inner_text('.gp-student-points >> nth=0') == '29.0')
            op('EL', 'modball'); ck(panel + ': Modul bali 58/70', '58/70' in pg.inner_text('[data-modball-pid=p1]').replace(' ', ''), pg.inner_text('[data-modball-pid=p1]')); pg.select_option('[data-modball]', '2'); pg.wait_for_timeout(300); ck(panel + ': 2-modul 20/70', '20/70' in pg.inner_text('[data-modball-pid=p1]')); shot(pg, 'dm_' + panel)
            op('TB'); ck(panel + ': Turbo 5', pg.inner_text('[data-rating-pid=p1] [data-rating-total]') == '5'); op('IE'); ck(panel + ': IELTS — Modul bali yo‘q', pg.locator('#view-groupProfile [data-tab=modball]').count() == 0)
            op('EL'); pg.evaluate("document.dispatchEvent(new CustomEvent('director:student-open',{detail:{id:'ep1EL'}}))"); pg.wait_for_timeout(300); pg.evaluate("[...document.querySelectorAll('#view-groupProfile [data-profile-tab=rating],#view-groupProfile [data-sx-tab=rating]')][0].click()"); pg.wait_for_timeout(300); ck(panel + ': profil', '3-modul a/b: 31 / 35' in pg.inner_text('#view-groupProfile'), pg.inner_text('#view-groupProfile')[-900:])
            ck(panel + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
