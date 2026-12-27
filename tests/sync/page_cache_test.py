"""Panel qurilmada saqlanadi (sw.js + na-update.js). python3 tests/sync/page_cache_test.py"""
import http.server,os,sys,threading,time
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S={'delay':0,'ver':'1','cut':False,'down':False,'swv':'na-pwa-v21','log':[]}
CT={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','png':'image/png','webmanifest':'application/json'}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        p=s.path.split('?')[0]
        if S['down'] : s.connection.close();return
        f=p.lstrip('/')
        if '.' not in f: f+='.html'
        fp=os.path.join(R,f)
        if not os.path.isfile(fp): s.send_error(404);return
        b=open(fp,'rb').read()
        if f=='sw.js': b=b.replace(b'const ON=',b'const ON=true||').replace(b"V='na-pwa-v21'",("V='%s'"%S['swv']).encode())
        S['log'].append(s.path)
        if f in('teacher.html','student.html','director.html'):
            b=b.replace(b'</head>',('<script>window.PV="%s"</script></head>'%S['ver']).encode(),1)
            if S['cut']: b=b[:len(b)//2]
            time.sleep(S['delay'])
        if f=='inbox.js': b+=('\nwindow.JV="%s";'%S['ver']).encode()
        s.send_response(200);s.send_header('content-type',CT.get(f.rsplit('.',1)[1],'application/octet-stream'));s.send_header('cache-control','no-cache');s.send_header('content-length',str(len(b)));s.end_headers()
        try:s.wfile.write(b)
        except Exception:pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{srv.server_port}'
bad=0
def ck(n,c,x=''):
    global bad;bad+=not c;print('OK  ' if c else 'XATO',n,x)
with sync_playwright() as p:
    b=p.chromium.launch();c=b.new_context()
    c.route('**/cdn.jsdelivr.net/**',lambda r:r.fulfill(path=R+'/vendor/supabase-2.45.4.js',content_type='text/javascript'));c.route('**/*.supabase.co/**',lambda r:r.abort());c.route('**/fonts.g*/**',lambda r:r.abort())
    pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:150]))
    vers=lambda:pg.evaluate('[window.PV,window.JV]')
    keys=lambda:pg.evaluate("caches.open('na-pages-1').then(c=>c.keys()).then(k=>k.map(x=>x.url.replace(location.origin,'')))")
    def op(path='/teacher'):
        t=time.time();pg.goto(U+path,wait_until='load');return time.time()-t
    op();pg.wait_for_timeout(7000);k=keys();ck('birinchi ochilishdan keyin sahifa va skripti saqlandi','/teacher' in k and '/inbox.js?p=%2Fteacher' in k and '/na-update.js?p=%2Fteacher' in k,k)
    S['delay']=6;t=op();ck('server 6 s kechiksa ham darhol ochildi',t<2.5,f'{t:.1f}s');S['delay']=0
    pg.wait_for_timeout(5500);ck('o‘zgarish yo‘q — xabar chiqmadi',pg.locator('#naNewVer').count()==0)
    S['ver']='2';op();ck('yangi versiya chiqqan payt: eski sahifa + eski skript (aralashmaydi)',vers()==['1','1'],vers())
    pg.wait_for_selector('#naNewVer',timeout=15000);ck('«Yangi versiya tayyor» chiqdi',True)
    with pg.expect_navigation(wait_until='load'): pg.click('#naNewVer button')
    ck('tugma bosilgach yangi sahifa + yangi skript',vers()==['2','2'],vers())
    S['ver']='3';S['cut']=True;op();pg.wait_for_timeout(6000);op();ck('yarim yuklangan sahifa saqlanmaydi',vers()==['2','2'],vers());S['cut']=False
    pg.wait_for_timeout(6500);S['down']=True;t=op();ck('server o‘chiq: qurilmadagi nusxa ochildi',vers()[0]=='3',f'{vers()} {t:.1f}s');S['down']=False
    S['swv']='na-pwa-v22';S['ver']='4';op();pg.wait_for_timeout(9000);op();ck('sw.js V oshirilsa — eski nusxa o‘chadi, keyingi ochilishda yangi versiya',vers()==['4','4'],vers())
    for path in('/director','/student'):
        op(path);pg.wait_for_timeout(8000);S['delay']=5;t=op(path);S['delay']=0;ck(path+' ham qurilmadan',t<4,f'{t:.1f}s')
    ck('Supabase va boshqa manzillar keshda yo‘q',all(x.startswith('/') and 'supabase' not in x for x in keys()),len(keys()))
    pg.wait_for_timeout(1000);c.set_offline(True)
    try: pg.goto(U+'/teacher');ck('internetsiz: oflayn ekran (avvalgidek)','NACloud' not in pg.content())
    except Exception as e: ck('internetsiz',False,str(e)[:100])
    ck('JS xato yo‘q',not errs,errs[:3])
sys.exit(bad>0)
