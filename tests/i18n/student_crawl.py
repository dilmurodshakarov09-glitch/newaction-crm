"""O'quvchi va marketing panellari: ru/kaa da bo'limlarni aylanib chiqish. python3 tests/i18n/student_crawl.py [ru|kaa]"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); lang = sys.argv[1] if len(sys.argv) > 1 else 'ru'
src = open(REPO + '/tests/student/module_lock_test.py').read().split('\ndef solve(')[0].replace("os.path.abspath(__file__)", repr(REPO + '/tests/student/x.py')).replace('PORT = 8799', 'PORT = 88' + ('31' if lang == 'ru' else '32')); exec(src)
GET = open(HERE + '/crawl.py').read().split('GET = r"""')[1].split('"""')[0]; left = {}
def grab(pg):
    for k, v in pg.evaluate(GET).items(): left[k] = left.get(k, 0) + v
SHOT = os.environ.get('SHOT'); c = [0]
def shot(pg, n):
    grab(pg)
    if SHOT: pg.screenshot(path=f'{SHOT}/stu{c[0]:02d}-{n}.png'); c[0] += 1
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_context(viewport={'width': 390, 'height': 844}).new_page(); pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort()); pg.add_init_script("localStorage.setItem('naUiLang','%s')" % lang)
    for f in ('student', 'director', 'teacher', 'index', 'staff', 'mobilograf', 'marketing'):
        pg.goto(f'http://127.0.0.1:{PORT}/{f}.html'); pg.wait_for_timeout(1500); shot(pg, 'login-' + f)
    bk = {**bank('Elementary', 3), **bank('Elementary', 5)}
    pg = mk(br, {**base, 'naUiLang': lang, '__session': 'p7', 'newActionContentV1': {'items': bk}}); shot(pg, 'home')
    ps = pg.evaluate("()=>[...new Set([...document.querySelectorAll('[data-act=nav]')].map(b=>b.dataset.p))]"); print(ps)
    for x in ps: nav(pg, x); shot(pg, x)
    for s in ('Grammar', 'Reading', 'Speaking', 'Writing', 'Listening', 'Exercises'):
        forge(pg, {'data-act': 'task', 'data-m': '5', 'data-s': s, 'data-p': '1'}); shot(pg, s)
    forge(pg, {'data-act': 'task', 'data-m': '5', 'data-s': 'Reading', 'data-p': '1'})
    pg.on('dialog', lambda d: (print('dialog', d.message[:90]), d.accept()))
    b = pg.evaluate("()=>[...document.querySelectorAll('#v button')].map(b=>b.dataset.act+'|'+b.innerText)"); print(b)
    pg.evaluate("()=>{const b=[...document.querySelectorAll('#v button')].find(b=>/start|begin/.test(b.dataset.act||''));b&&b.click()}"); pg.wait_for_timeout(600); shot(pg, 'run')
    print('xato', pg.errs[:4])
    mk2 = br.new_context(viewport={'width': 390, 'height': 844}).new_page(); er = []; mk2.on('pageerror', lambda e: er.append(str(e)[:200])); mk2.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    mk2.add_init_script("localStorage.setItem('naUiLang','%s');sessionStorage.setItem('naMarketingManagerDemoSession','1')" % lang); mk2.goto(f'http://127.0.0.1:{PORT}/marketing.html'); mk2.wait_for_timeout(1500); shot(mk2, 'mm')
    for v in mk2.evaluate("()=>[...new Set([...document.querySelectorAll('nav a[href^=\"#\"],nav [data-view]')].map(a=>a.getAttribute('href')||a.dataset.view))]"):
        mk2.evaluate("v=>{const a=document.querySelector(`nav a[href=\"${v}\"],nav [data-view=\"${v}\"]`);a&&a.click()}", v); mk2.wait_for_timeout(400); shot(mk2, 'mm')
    print('marketing xato', er[:3]); br.close()
srv.terminate()
out = [k for k in left if re.search(r"(?<![A-Za-z‘’-])[a-z][a-z‘’]{2,}", k)]; print(len(out)); print('\n'.join(x[:200] for x in out))
