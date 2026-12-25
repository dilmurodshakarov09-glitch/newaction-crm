"""O'quvchi paneli, Kids/Rus/Turk (Dilmurod, 2026-12-22): «Modullar» yo'q, «Natijalarim»da ustoz qo'ygan baholar. Soxta ma'lumot.
Ishga tushirish: python3 tests/student/lang_results_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8799
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TK = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
M = TK.strftime('%Y-%m')
FIRST = M + '-01'
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def grp(name, direction, extra):
    g = {'days': ALL, 'name': name, 'room': '1', 'time': '00:00', 'duration': 60, 'price': 1, 'branch': '26-mikrorayon', 'course': 'Elementary',
         'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction, 'startDate': FIRST, 'endDate': '2027-10-06'}
    g.update(extra)
    return g


TD = TK.strftime('%Y-%m-%d')
PM = (TK.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y-%m')


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){if(seed.__session)sessionStorage.setItem('naStudentSession',seed.__session);for(const k in seed)if(k!=='__session')localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def page(br, panel, seed):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    pg.wait_for_timeout(2800)
    return pg




def stu(br, dirs, groups, daily, marks, w=390):
    sh = {'groups': [grp(n, d, dict(x, startDate='2026-01-01')) for n, d, x in groups],
          'people': [{'id': 'p1', 'name': 'Ali Bir', 'phone': '+998 90 111 22 31', 'pin': '1234', 'directions': dirs}, {'id': 'p2', 'name': 'Vali Ikki'}],
          'enrollments': [{'id': f'e{i}', 'group': n, 'joined': '2026-01-01', 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': marks.get(n, {})} for i, (n, d, x) in enumerate(groups)],
          'events': [{'id': 'v1', 'type': 'group-module', 'group': groups[0][0], 'lessonDate': FIRST, 'topic': 'A1 · 6A modul', 'date': FIRST}], 'marketingShares': {}}
    pg = page(br, 'student', {'newActionDemoOffV1': '1', 'newActionDirectorSharedV1': sh, 'newActionKidsV1': {'grades': [], 'daily': daily}, 'newActionStudentAppV1': {'v10': 1, 'u': {}}, '__session': 'p1'})
    return pg


def nav(pg, p):
    pg.evaluate("p=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.append(b);b.click();b.remove()}", p); pg.wait_for_timeout(500)


T = {'book': 'Turk tili', 'klevel': 1, 'kmod': 16, 'course': 'Turk tili A1'}; R = {'book': 'Rus tili', 'klevel': 1, 'kmod': 2, 'course': 'Rus tili A1'}
K = {'book': 'Go Getter', 'klevel': 1, 'kmod': 2, 'course': 'Go Getter 1'}; E = {'course': 'Elementary', 'module': '3-modul', 'part': 'a/b'}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for d, x in [('Turk tili', T), ('Rus tili', R), ('Kids', K)]:
            pg = stu(br, [d], [('G-1', d, x)], {'p1': {FIRST: 31, PM + '-05': 20}, 'p2': {FIRST: 7}}, {'G-1': {FIRST: 'present', PM + '-05': 'late', PM + '-06': 'absent', PM + '-07': 'present'}})
            menus = pg.evaluate("()=>[...document.querySelectorAll('#bnav [data-p],#sidenav [data-p]')].map(b=>b.dataset.p)")
            ck(d + ': menyuda «Modullar» yo‘q, «Natijalarim» bor', 'modules' not in menus and menus.count('results') == 2 and 'group' in menus, menus)
            nav(pg, 'home'); body = pg.inner_text('#v')
            ck(d + ': bosh sahifada modul/skill ballari bloki yo‘q', 'Modul ballari' not in body and 'Skillar bo‘yicha' not in body and pg.locator('#v [data-p=results]').count() == 1, body[:300])
            pg.locator('#v [data-p=results]').click(); pg.wait_for_timeout(500)
            r = pg.inner_text(f'[data-man-day="{FIRST}"]')
            ck(d + ': ustoz bahosi, mavzu, davomat', '31/35' in r and '6A' in r and 'A1 ·' not in r and 'Keldi' in r, r)
            ck(d + ': boshqa o‘quvchi bahosi yo‘q', pg.inner_text('[data-man-sum]').startswith('31'), pg.inner_text('[data-man-sum]'))
            pg.screenshot(path=f'/tmp/res_{d[:4].strip()}.png')
            pg.locator('[data-act=kgm][data-d="-1"]').click(); pg.wait_for_timeout(500)
            q = lambda n: pg.inner_text(f'[data-man-day="{PM}-{n}"]')
            ck(d + ': oldingi oy, yangisi tepada', '20/35' in q('05') and 'Kelmadi' in q('06') and 'Hali qo‘yilmagan' in q('07') and pg.evaluate("()=>[...document.querySelectorAll('[data-man-day]')].map(e=>e.dataset.manDay.slice(8))") == ['07', '06', '05'])
            ck(d + ': jami/o‘rtacha faqat baholanganlardan', pg.inner_text('[data-man-sum]').startswith('20') and pg.inner_text('[data-man-avg]').startswith('20'))
            pg.evaluate("([k])=>{const v=JSON.parse(localStorage.getItem('newActionKidsV1'));v.daily.p1[k]=34;localStorage.setItem('newActionKidsV1',JSON.stringify(v))}", [PM + '-07']); nav(pg, 'results')
            ck(d + ': ustoz yangi baho qo‘ysa chiqadi', '34/35' in q('07'))
            nav(pg, 'modules'); ck(d + ': eski havola bilan ham modullar ochilmaydi', 'Skillarni o‘zingiz sinab' not in pg.inner_text('#v') and pg.locator('#v h1').count() == 1)
            ck(d + ': JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        # ingliz + rus: har kurs o'zicha (2026-12-23, Dilmurod)
        pg = stu(br, ['Ingliz tili', 'Rus tili'], [('G-R', 'Rus tili', R), ('G-E', 'Ingliz tili', E)], {'p1': {FIRST: 28}}, {'G-R': {FIRST: 'present'}})
        menus = lambda: pg.evaluate("()=>[...document.querySelectorAll('#sidenav [data-p]')].map(b=>b.dataset.p)"); act = lambda q: (pg.locator(q).click(), pg.wait_for_timeout(400)); v = lambda: pg.inner_text('#v')
        act('[data-act=course][data-c="Ingliz tili"]'); ck('Ingliz+Rus, ingliz: Modullar bor', 'modules' in menus() and pg.locator('.dirbar button').count() == 2, menus())
        nav(pg, 'results'); ck('ingliz natijalarida rus baholari aralashmaydi', pg.locator('[data-man]').count() == 0 and pg.locator('#v table').count() >= 1)
        nav(pg, 'courses'); act('[data-act=course][data-c="Rus tili"]'); pg.screenshot(path='/tmp/er_rus.png')
        b = pg.evaluate("()=>[...document.querySelectorAll('#bnav [data-p]')].map(b=>b.dataset.p)")
        ck('Rus tili ichida: Modullar yo‘q, Guruhim va Словарь bor', 'modules' not in menus() + b and 'group' in b and 'Словарь' in pg.locator('#sidenav').text_content(), (menus(), b))
        nav(pg, 'home'); ck('Rus tili: bosh sahifa ham rus kursi', 'G-R' in v() and 'G-E' not in v(), v()[:300])
        nav(pg, 'group'); pg.screenshot(path='/tmp/er_group.png'); ck('Rus tili: Mening guruhim = rus guruhi', pg.inner_text('.kgb') == 'G-R', pg.inner_text('.kgb'))
        act('[data-act=gt][data-k=chat]'); pg.fill('#cf [name=t]', 'salom rus'); pg.click('#cf button'); pg.wait_for_timeout(300)
        ck('Rus guruhi chati rus guruhiga yoziladi', pg.evaluate("()=>JSON.parse(localStorage.newActionDirectorSharedV1).events.filter(e=>e.type==='groupmsg').map(e=>e.group)") == ['G-R'] and 'salom rus' in v())
        nav(pg, 'results'); ck('Rus tili: Natijalarimda faqat rus baholari', '28/35' in pg.inner_text(f'[data-man-day="{FIRST}"]') and pg.locator('[data-man]').count() == 1 and pg.locator('#v table').count() == 0)
        nav(pg, 'words'); ck('Rus tili: rus lug‘ati', 'slovar.html' in pg.get_attribute('#v iframe', 'src'))
        act('[data-act=cdir][data-c="Ingliz tili"]'); ck('tepadagi tugma bilan inglizga o‘tadi', 'wordlist.html' in pg.get_attribute('#v iframe', 'src') and 'modules' in menus())
        nav(pg, 'group'); ck('ingliz: Mening guruhim = ingliz guruhi', pg.inner_text('.kgb') == 'G-E')
        act('[data-act=cgrp]:has-text("G-R")'); ck('Mening guruhim ichida guruh almashadi, menyu ham', pg.inner_text('.kgb') == 'G-R' and 'modules' not in menus())
        act('#nav-back'); ck('orqaga: ingliz guruhi qaytadi', pg.inner_text('.kgb') == 'G-E' and 'modules' in menus())
        nav(pg, 'profile'); ck('profilda ikkala guruh', 'G-R' in v() and 'G-E' in v())
        for p in ('rank', 'balance', 'notices', 'more', 'exams', 'modules'): nav(pg, p)
        ck('gorizontal siljish yo‘q', pg.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1')); ck('Ingliz+Rus: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
        pg = stu(br, ['Kids'], [('K-1', 'Kids', K), ('K-2', 'Kids', K)], {}, {}); nav(pg, 'group'); act('[data-act=cgrp]:has-text("K-2")')
        ck('Kids 2 guruh: ikkalasi ham ochiladi', pg.inner_text('.kgb') == 'K-2' and pg.locator('.dirbar').count() == 1 and not pg.errs, pg.errs); pg.context.close()
        pg = stu(br, ['Ingliz tili'], [('G-E', 'Ingliz tili', E)], {}, {}); menus = pg.evaluate("()=>[...document.querySelectorAll('#bnav [data-p]')].map(b=>b.dataset.p)"); nav(pg, 'results')
        ck('Ingliz: o‘zgarmagan', 'modules' in menus and pg.locator('[data-man]').count() == 0 and pg.locator('.dirbar').count() == 0 and not pg.errs, pg.errs); pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
