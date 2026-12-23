"""Google shrift serveri javob bermasa ham sahifalar darhol ochiladi. python3 tests/sync/open_speed_test.py"""
import functools,http.server,os,sys,threading
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=R));threading.Thread(target=srv.serve_forever,daemon=True).start()
bad=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for f in 'director manager admin teacher supporter marketing slovar sozluk wordlist'.split():
        c=b.new_context();held=[]
        c.route('**/fonts.g*/**',lambda r:held.append(r))  # hech qachon javob bermaydi
        c.route('**/cdn.jsdelivr.net/**',lambda r:r.fulfill(path=R+'/vendor/supabase-2.45.4.js',content_type='text/javascript'))
        c.route('**/*.supabase.co/**',lambda r:r.abort())
        pg=c.new_page();ok=True;pg.goto(f'http://127.0.0.1:{srv.server_port}/{f}.html',wait_until='commit')
        try: pg.wait_for_function("performance.getEntriesByName('first-contentful-paint').length>0",timeout=10000)
        except Exception: ok=False
        bad+=not ok;print('OK ' if ok else 'XATO',f,f'(ushlab turilgan shrift so‘rovi: {len(held)})')
        for r in held:
            try:r.abort()
            except Exception:pass
        c.close()
    # shrift kelsa — qo'llanadi
    c=b.new_context();c.route('**/fonts.g*/**',lambda r:r.fulfill(content_type='text/css',body='body{--shrift:1}'))
    c.route('**/*.supabase.co/**',lambda r:r.abort());c.route('**/cdn.jsdelivr.net/**',lambda r:r.fulfill(path=R+'/vendor/supabase-2.45.4.js',content_type='text/javascript'))
    pg=c.new_page();pg.goto(f'http://127.0.0.1:{srv.server_port}/director.html')
    ok=pg.evaluate("getComputedStyle(document.body).getPropertyValue('--shrift').trim()")=='1';bad+=not ok;print('OK ' if ok else 'XATO','shrift kelgach qo‘llanadi')
sys.exit(bad>0)
