"""«Xabarlar» (inbox.js + tools/sql/2026-12-inbox.sql): 6 panel haqiqiy SQL funksiyalari (lokal Postgres) bilan. Soxta ma'lumot.
Ishga tushirish: python3 tests/inbox/inbox_ui_test.py   (rasmlar: SHOTS=/tmp/x)"""
import json, os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(R, 'tests', 'sync'))
from playwright.sync_api import sync_playwright
from fake_cloud import open_panel, CLIENT
from pg_cloud import start, PgCloud, DS
PORT = 8821; SHOT = os.environ.get('SHOTS'); fails = []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:600], flush=True)
    if not c: fails.append(n)


def st(i, name, role, br, ph): return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': br, 'status': 'Faol', 'v': 1}


REG = {'history': [], 'list': [st('dddddddd', 'Dir', 'Direktor', 'Markaz', '+998907777777'), st('ffffffff', 'Mgr', 'Filial menejeri', '26-mikrorayon', '+998906666666'), st('99999999', 'Adm', 'Administrator', '26-mikrorayon', '+998908888888'),
                               st('aaaaaaaa', 'Ali Teacher', 'O‘qituvchi', '26-mikrorayon', '+998901111111'), st('cccccccc', 'Sup One', 'Supporter', '26-mikrorayon', '+998903333333')]}
F = time.strftime('%Y-%m-01')
SH = {'groups': [{'days': ['mon'], 'name': 'G1', 'time': '10:30', 'room': '1', 'price': 1, 'branch': '26-mikrorayon', 'course': 'Elementary', 'status': 'Faol', 'endDate': '2027-10-06', 'teacher': 'Ali Teacher', 'teacherId': 'aaaaaaaa', 'capacity': 12, 'duration': 90, 'direction': 'Ingliz tili', 'startDate': F}],
      'people': [{'id': 'p1', 'name': 'Aziz <b>Karimov</b>', 'phone': '+998 91 000 00 01', 'pin': '1', 'directions': ['Ingliz tili']}, {'id': 'p2', 'name': 'Hisobsiz Bola', 'phone': '+998 91 000 00 02', 'directions': ['Ingliz tili']}], 'enrollments': [{'id': 'e2', 'group': 'G1', 'joined': F, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {}}, {'id': 'e1', 'group': 'G1', 'joined': F, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}}], 'events': [], 'marketingShares': {}, 'migs': {}}
G = start('55475', {DS: SH, 'newActionStaffRegistryV1': REG, 'newActionDemoOffV1': 1, 'newActionFinanceMockV1': {'payments': [], 'expenses': [], 'debts': []}, 'newActionStudentAppV1': {'u': {}}, 'newActionKidsV1': {'daily': {}, 'grades': []}})
psql = G['psql']; U = G['U']; U['adm'] = '99999999-9999-9999-9999-999999999999'; U['stu'] = '99999999-0000-0000-0000-000000000001'
psql("create or replace function app_private.d9(t text) returns text language sql immutable as $$ select right(regexp_replace(coalesce(t,''),'\\D','','g'),9) $$;"
     f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{U['adm']}','admin','{G['B26']}','Adm','+998908888888'),('{U['stu']}','student',null,'Aziz','+998910000001')")
psql(f=os.path.join(R, 'tools/sql/2026-12-inbox.sql')); psql(f=os.path.join(R, 'tools/sql/2026-12-inbox-all-students.sql'))
CL = PgCloud(G, REG, {'dddddddd': 'dir', 'ffffffff': 'mgr', '99999999': 'adm', 'aaaaaaaa': 'teacher', 'cccccccc': 'sup', 'p1': 'stu'})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', R], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
PH = {'width': 390, 'height': 844}
P = {'dir': ('director', 'dddddddd', 'super_admin', 'Markaz'), 'mgr': ('manager', 'ffffffff', 'manager', '26-mikrorayon'), 'adm': ('admin', '99999999', 'admin', '26-mikrorayon'), 'teacher': ('teacher', 'aaaaaaaa', 'teacher', '26-mikrorayon'), 'sup': ('supporter', 'cccccccc', 'supporter', '26-mikrorayon')}
BELL = {'dir': '#director-notifications', 'mgr': '#manager-notifications', 'adm': '#manager-notifications', 'teacher': '.mm-bell >> visible=true', 'sup': '.mm-bell >> visible=true'}
NAME = {'dir': 'Dir', 'mgr': 'Mgr', 'adm': 'Adm', 'teacher': 'Ali Teacher', 'sup': 'Sup One'}


def student(br):
    ctx = br.new_context(viewport=PH); pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    js = CLIENT.replace('%PORT%', str(PORT)).replace('%UID%', 'u-p1')
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.fulfill(body=js, content_type='text/javascript') if 'supabase' in r.request.url else r.abort())
    pg.route('**/__cloud', CL.route({'sid': 'p1', 'role': 'student', 'branch': '', 'profile': {'id': 'u-p1', 'full_name': 'Aziz', 'phone': '+998910000001', 'role': 'student', 'active': True}}))
    seed = {'newActionDemoOffV1': '1', DS: SH, 'newActionStudentAppV1': {'v10': 1, 'u': {}}, 'newActionKidsV1': {'daily': {}, 'grades': []}}
    pg.add_init_script("(()=>{const s=%s;if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}sessionStorage.setItem('naStudentSession','p1')})()" % json.dumps(seed))
    pg.goto(f'http://127.0.0.1:{PORT}/student.html'); pg.wait_for_timeout(4000); return pg


def nav(pg, p): pg.evaluate("p=>{const b=document.createElement('button');b.dataset.act='nav';b.dataset.p=p;document.body.append(b);b.click();b.remove()}", p); pg.wait_for_timeout(400)
def poll(pg): pg.evaluate("()=>window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(900)
def shot(pg, n):
    if SHOT: pg.screenshot(path=f'{SHOT}/{n}.png')


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        s = student(br); nav(s, 'notices'); shot(s, 'stu-page')
        ck('o‘quvchi: Bildirishnomalarda «Yangi xabar»', s.locator('[data-inbox=new]').is_visible())
        s.click('[data-inbox=new]'); s.wait_for_selector('.nib-c'); t = s.inner_text('#nib-people')
        ck('o‘quvchi: direktor, menejer, admin, ustoz, supporter tanlanadi', all(x in t for x in ['Markaz direktori', 'Filial menejeri', 'Filial administratori', 'O‘qituvchi', 'Supporter', 'Ali Teacher', 'G1']), t)
        s.click('[data-n=send]'); ck('oluvchisiz yuborilmaydi', 'Kimga' in s.inner_text('.nib-er'))
        for w in P:
            if w != 'dir': s.click('[data-inbox=new]' if s.locator('dialog.nib').count() == 0 else '[data-n=back]'); s.wait_for_timeout(300); s.click('[data-n=new]'); s.wait_for_selector('.nib-c')
            s.locator('.nib-c', has_text=NAME[w]).click(); s.click(f"[data-n=kind][data-k={'shikoyat' if w == 'dir' else 'taklif'}]"); s.fill('#nib-text', f'Salom {w}\n<img src=x onerror=window.X=1>')
            if w == 'dir':
                shot(s, 'stu-new')
                CL.fail = lambda who, n, a: {'message': 'Failed to fetch', 'code': ''} if n == 'inbox_send' else None   # server yozdi, javob yetib kelmadi
                s.click('[data-n=send]'); s.wait_for_function("()=>document.querySelector('.nib-er').textContent.includes('Aloqa')"); CL.fail = None
                ck('aloqa uzilsa: matn va tanlov joyida', s.input_value('#nib-text').startswith('Salom dir') and s.locator('.nib-c[aria-pressed=true]').count() == 1)
            s.click('[data-n=send]'); s.wait_for_selector('.nib-m.me')
        ck('5 xabar yozildi, qayta yuborishda nusxa yo‘q', psql('select count(*) from app_private.inbox_threads') == '5', psql('select count(*) from app_private.inbox_threads'))
        shot(s, 'stu-thread'); s.click('[data-n=close]')
        for w, a in P.items():
            size = PH if w in ('teacher', 'sup') else None; pg = open_panel(br, CL, PORT, *a, size=size)
            if size: pg.evaluate("([k,v])=>sessionStorage.setItem(k,v)", ['naTeacherSession' if w == 'teacher' else 'naSupporterSession', a[1]]); pg.reload()
            pg.wait_for_timeout(2600); poll(pg)
            ck(w + ': yangi xabar haqida ekranda xabar', pg.locator('.nib-t').count() == 1 and 'Aziz <b>Karimov</b>' in pg.inner_text('.nib-t'), pg.locator('.nib-t').count())
            pg.evaluate("()=>document.querySelectorAll('.nib-t').forEach(x=>x.remove())"); b = pg.locator(BELL[w]).first
            n = int(''.join(c for c in b.inner_text() if c.isdigit()) or 0); ck(w + ': qo‘ng‘iroqchada son', n >= 1, b.inner_text())
            shot(pg, w + '-home'); b.click(); pg.wait_for_selector('[data-inbox-card]'); shot(pg, w + '-bell')
            ck(w + ': bildirishnoma oynasida Xabarlar bloki (1 yangi)', pg.inner_text('[data-inbox-card] [data-inbox-n]') == '1')
            pg.click('[data-inbox=list]'); pg.wait_for_selector('.nib-i.new'); t = pg.inner_text('.nib-i.new'); shot(pg, w + '-list')
            ck(w + ': ro‘yxatda ism, guruh, turi', 'Aziz <b>Karimov</b>' in t and 'G1' in t and ('Shikoyat' if w == 'dir' else 'Taklif') in t, t)
            pg.click('.nib-i.new'); pg.wait_for_selector('.nib-m'); ck(w + ': matn to‘liq, HTML ishlamaydi', '<img src=x' in pg.inner_text('.nib-m') and pg.evaluate('()=>window.X') is None)
            pg.fill('#nib-text', 'Javob ' + w); pg.wait_for_timeout(200); poll(pg); ck(w + ': yangilanish yozilayotgan matnni o‘chirmaydi', pg.input_value('#nib-text') == 'Javob ' + w)
            pg.click('[data-n=send]'); pg.wait_for_selector('.nib-m.me'); shot(pg, w + '-thread')
            pg.wait_for_timeout(500); ck(w + ': o‘qilgach son nol', pg.evaluate('()=>NAInbox.n') == 0)
            pg.click('[data-n=back]'); pg.click('[data-n=new]'); pg.wait_for_selector('.nib-c'); t = pg.inner_text('#nib-people')
            ck(w + ': o‘quvchi va xodimlarga yoza oladi', 'Aziz <b>Karimov</b>' in t and all(v in t for k, v in NAME.items() if k != w), t)
            pg.fill('#nib-q', 'g1'); ck(w + ': guruh bo‘yicha qidiruv, panelga kirmagan o‘quvchi ham bor', pg.locator('.nib-c').count() == 2 and 'Hisobsiz Bola · G1 · panelga hali kirmagan' in pg.inner_text('#nib-people'), pg.inner_text('#nib-people'))
            bx = pg.evaluate("()=>{const r=document.querySelector('dialog.nib').getBoundingClientRect(),b=document.querySelector('.nib-b');return r.left>=0&&r.right<=innerWidth+1&&r.bottom<=innerHeight+1&&b.scrollWidth<=b.clientWidth+1}"); ck(w + ': oyna ekranga sig‘adi', bx)
            if w == 'teacher':
                pg.locator('.nib-c', has_text='Hisobsiz').click(); pg.fill('#nib-text', 'Salom'); pg.click('[data-n=send]'); pg.wait_for_selector('.nib-m.me'); ck('hisobsizga yozildi, izohi bor', 'paneliga kirganda' in pg.inner_text('#nib-msgs')); pg.click('[data-n=back]'); pg.click('[data-n=new]'); pg.wait_for_selector('.nib-c')
                pg.fill('#nib-q', 'mgr'); pg.locator('.nib-c', has_text='Mgr').click(); pg.click('[data-k=xabar][data-n=kind]'); pg.fill('#nib-text', 'Menejerga'); pg.click('[data-n=send]'); pg.wait_for_selector('.nib-m.me')
            pg.click('[data-n=close]'); pg.wait_for_timeout(300); ck(w + ': yopiladi, JS xato yo‘q', pg.locator('dialog.nib').count() == 0 and not pg.errs, pg.errs); pg.context.close()
        ck('xodim → xodim xabari menejerga yetdi', psql(f"select b_new from app_private.inbox_threads where a='{U['teacher']}' and b='{U['mgr']}'") == '1')
        poll(s); ck('o‘quvchi: 5 javob, menyuda son', s.evaluate('()=>NAInbox.n') == 5 and '(5)' in s.inner_text('#bnav'), s.inner_text('#bnav'))
        nav(s, 'notices'); s.evaluate("()=>document.querySelectorAll('.nib-t').forEach(x=>x.remove())"); s.click('[data-inbox=list]'); s.wait_for_selector('.nib-i.new'); shot(s, 'stu-list')
        s.click('[data-n=filter][data-k=shikoyat]'); ck('o‘quvchi: tur bo‘yicha filtr', s.locator('.nib-i').count() == 1); s.click('.nib-i'); s.wait_for_selector('.nib-m:not(.me)')
        ck('o‘quvchi: direktor javobi', 'Javob dir' in s.inner_text('#nib-msgs')); shot(s, 'stu-reply'); s.wait_for_timeout(400); ck('o‘quvchi: son kamaydi', s.evaluate('()=>NAInbox.n') == 4)
        ck('o‘quvchi: JS xato yo‘q', not s.errs, s.errs)
    finally:
        br.close(); srv.terminate()
print('FAILS:', fails); raise SystemExit(1 if fails else 0)
