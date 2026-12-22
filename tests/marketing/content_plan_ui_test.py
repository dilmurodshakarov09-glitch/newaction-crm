"""Direktor «🗓 Haftalik kontent reja» testi (soxta ma'lumot, haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/marketing/content_plan_ui_test.py

Dilmurod talablari (2026-12-20):
 - reja haftaning 7 kuni bo'yicha emas, suratga olish (topshirish) kunlari bo'yicha bo'linadi; joylash sanasi kartada qoladi;
 - «Qabul qilindi» videoning oynasida «Yopish» yonida «📤 Joylash» tugmasi (joylandi deb belgilaydi, tarixga yoziladi);
 - qaysi videolar joylangani ko'rinadi (hafta hisobida «Joylandi N/M»);
 - yangi hafta kelsa ham eski haftaning joylanmagan / suratga olinmagan videolari ko'rinib turadi;
 - haftaning hamma videosi joylangandan keyingina hafta arxivga tushadi;
 - video kutubxonaga (operatorning «Qaysi video?» ro'yxati) faqat joylangach tushadi, sana = haqiqiy joylangan kun;
   «Qabul qilish» kutubxonaga qo'shmaydi; mobilograf joylagan (kutubxonaga yetmagan) videolarni direktor paneli o'zi qo'shadi."""
import json, os, subprocess, time
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8796
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
SHOT = os.environ.get('SHOT_DIR')


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:600]))
    if not cond:
        fails.append(name)


def st(i, name, role, ph, pos=None, br='Markaz'):
    return {'id': i, 'name': name, 'role': role, 'position': pos or role, 'phone': ph, 'branch': br, 'pin': '900900', 'status': 'Faol', 'v': 1}


def d(x):
    return x.isoformat()


def plan(T):
    M = T - timedelta(days=T.weekday())  # shu haftaning dushanbasi

    def it(i, w, kind, n, status, due, pub, **kw):
        x = {'id': i, 'weekId': w, 'kind': kind, 'n': n, 'title': 'Video ' + i, 'course': 'IELTS', 'branch': 'Markaz', 'platform': 'Instagram',
             'hook': 'Hook ' + i, 'scenes': [{'shot': 'a', 'say': 'b', 'onscreen': 'c'}], 'caption': 'Caption ' + i, 'hashtags': ['#na'], 'cta': 'Yozing',
             'durationSec': 30, 'dueDate': d(due), 'publishDate': d(pub), 'status': status, 'who': 'MOB-1', 'drive': '', 'returnNote': '', 'log': []}
        if status in ('Tekshiruvda', 'Qabul qilindi', 'Joylandi'):
            x['drive'] = 'https://drive.google.com/file/d/' + i
        if status == 'Joylandi':
            x['postedAt'] = d(pub) + 'T10:00:00.000Z'
        x.update(kw)
        return x

    W = lambda i, ws: {'id': i, 'weekStart': d(ws), 'status': 'Tasdiqlandi', 'order': {'posts': 1, 'reels': 3}, 'createdAt': d(ws) + 'T00:00:00Z'}
    wA, wB, wC, wZ = M - timedelta(14), M - timedelta(7), M, M - timedelta(21)
    weeks = [W('wZ', wZ), W('wA', wA), W('wB', wB), W('wC', wC)]
    items = [
        # 3 hafta oldin: hammasi joylangan → arxiv
        it('z1', 'wZ', 'post', 1, 'Joylandi', wZ - timedelta(6), wZ),
        it('z2', 'wZ', 'reels', 1, 'Joylandi', wZ - timedelta(4), wZ + timedelta(2)),
        # 2 hafta oldin: bittasi qabul qilingan, joylanmagan → ochiq
        it('a1', 'wA', 'post', 1, 'Joylandi', wA - timedelta(6), wA),
        it('a2', 'wA', 'reels', 1, 'Qabul qilindi', wA - timedelta(4), wA + timedelta(3), videoId='vOld'),  # eski qoida: qabulda kutubxonaga tushgan
        # o'tgan hafta: bittasi suratga olinmagan → ochiq
        it('b1', 'wB', 'post', 1, 'Joylandi', wB - timedelta(6), wB),
        it('b2', 'wB', 'reels', 1, 'Yuborildi', wB - timedelta(2), wB + timedelta(5)),
        # shu hafta: topshirish kunlari Se/Pa/Sh (joylash haftasidan oldin)
        it('c1', 'wC', 'post', 1, 'Qabul qilindi', wC - timedelta(6), wC),
        it('c2', 'wC', 'reels', 1, 'Joylandi', wC - timedelta(6), wC + timedelta(1)),
        it('c3', 'wC', 'reels', 2, 'Tekshiruvda', wC - timedelta(4), wC + timedelta(3)),
        it('c4', 'wC', 'reels', 3, 'Yuborildi', wC - timedelta(2), wC + timedelta(5)),
    ]
    lib = {'list': [{'id': 'vOld', 'title': 'Video a2', 'date': d(wA + timedelta(3)), 'platform': 'Instagram', 'contentItemId': 'a2'},
                    {'id': 'vMan', 'title': 'Qo‘lda qo‘shilgan', 'date': '2026-01-01', 'platform': 'Instagram'}]}
    return M, {'v': 1, 'weeks': weeks, 'items': items}, lib


def seed():
    reg = {'list': [st('D-001', 'Test Direktor', 'Direktor', '+998 90 000 00 03'),
                    st('MOB-1', 'Test Mobilograf', 'Marketing xodimi', '+998 90 000 00 09', 'Mobilograf')], 'history': []}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg,
            'newActionDirectorSharedV1': {'groups': [], 'people': [], 'enrollments': [], 'events': [], 'marketingShares': {}},
            'newActionDirectorLeadsDemoV1': {'leads': [], 'deleted': [], 'sources': [], 'srcHidden': [], 'locks': {}, 'mkDemo': 1},
            'newActionVideoLibV1': {'list': []},
            'newActionAuthSessionV1': {'staffId': 'D-001', 'v': 1, 'at': 1}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}"
            "sessionStorage.setItem('newActionAuthSessionV1',JSON.stringify(seed.newActionAuthSessionV1))}catch(e){}})()") % json.dumps(s)


SECTIONS = "()=>[...document.querySelectorAll('.cp-week')].map(w=>w.dataset.cpWeekview)"


def cols(pg, ws):
    return pg.evaluate("ws=>[...document.querySelectorAll(`.cp-week[data-cp-weekview='${ws}'] .cp-day h5`)].map(h=>h.textContent.replace(/\\s+/g,' ').trim())", ws)


def wsum(pg, ws):
    return pg.evaluate("ws=>(document.querySelector(`.cp-week[data-cp-weekview='${ws}'] .cp-wsum`)||{}).textContent?.replace(/\\s+/g,' ').trim()||''", ws)


def item(pg, i):
    return pg.evaluate("i=>JSON.parse(localStorage.getItem('newActionContentPlanV1')).items.find(x=>x.id===i)", i)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        ctx = br.new_context(viewport={'width': 1400, 'height': 950})
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
        pg.add_init_script(init_js(seed()))
        pg.goto(f'http://127.0.0.1:{PORT}/director.html')
        pg.wait_for_timeout(2500)
        T = date.fromisoformat(pg.evaluate("()=>DirectorStore.today()"))
        M, P, LIB = plan(T)
        TZ = pg.evaluate("()=>new Date(Date.now()+5*36e5).toISOString().slice(0,10)")
        NW = M + timedelta(7)
        pg.evaluate("([p,l])=>{localStorage.setItem('newActionContentPlanV1',JSON.stringify(p));localStorage.setItem('newActionVideoLibV1',JSON.stringify(l))}", [P, LIB])
        pg.evaluate("()=>document.querySelector('nav a[data-view=marketing]')?.click()")
        pg.wait_for_timeout(500)
        pg.evaluate("()=>document.querySelector('[data-marketing-tab=plan]')?.click()")
        pg.wait_for_timeout(600)

        # --- ochiq haftalar: eski joylanmaganlar ko'rinib turadi, hammasi joylangan hafta arxivda
        secs = pg.evaluate(SECTIONS)
        ck('ochiq ko‘rinish: shu hafta, o‘tgan hafta va 2 hafta oldingi (joylanmagan videosi bor) haftalar ko‘rinadi',
           d(M) in secs and d(M - timedelta(7)) in secs and d(M - timedelta(14)) in secs, secs)
        ck('ochiq ko‘rinish: hammasi joylangan hafta (3 hafta oldin) ko‘rinmaydi — arxivda', d(M - timedelta(21)) not in secs, secs)
        ck('ochiq ko‘rinish: keyingi hafta uchun buyurtma formasi ham bor', pg.locator('[data-cp-form]').count() == 1)
        arch = pg.evaluate("()=>[...document.querySelectorAll('[data-cp-week] option')].map(o=>o.value)")
        ck('«Arxiv» tanlovida faqat hammasi joylangan hafta', d(M - timedelta(21)) in arch and d(M - timedelta(14)) not in arch and d(M) not in arch, arch)
        al = pg.evaluate("()=>document.querySelector('[data-cp-leftover]')?.textContent.replace(/\\s+/g,' ').trim()||''")
        ck('tepada ogohlantirish: o‘tgan haftalardan 2 ta video joylanmagan (1 tasi suratga olinmagan)', '2 ta' in al and '1 ta' in al, al)
        old = pg.evaluate("ws=>document.querySelector(`.cp-week[data-cp-weekview='${ws}']`)?.textContent||''", d(M - timedelta(7)))
        ck('o‘tgan hafta belgisi bor', 'O‘tgan hafta' in old, old[:200])

        # --- kutubxona: joylangan, lekin kutubxonaga yetmagan videolar (mobilograf joylagan) o'zi qo'shiladi
        lib = lambda: pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionVideoLibV1')).list")
        L = lib()
        byc = {v.get('contentItemId'): v for v in L if v.get('contentItemId')}
        ck('joylangan 5 ta video kutubxonaga qo‘shildi (sana = joylangan kun)', all(k in byc for k in ['z1', 'z2', 'a1', 'b1', 'c2']) and byc['c2']['date'] == d(M + timedelta(1)) and len(L) == 7, [(v.get('contentItemId'), v.get('date')) for v in L])
        ck('qabul qilingan, joylanmagan video kutubxonaga qo‘shilmadi', 'c1' not in byc and byc.get('a2', {}).get('id') == 'vOld', list(byc))
        ck('reja yozuvi kutubxona videosiga bog‘landi', item(pg, 'c2').get('videoId') == byc['c2']['id'] and bool(item(pg, 'c2').get('libAt')), item(pg, 'c2'))
        pg.evaluate("()=>{window.dispatchEvent(new CustomEvent('na:content-plan-changed'))}")
        pg.wait_for_timeout(300)
        ck('qayta yangilanganda dublikat yo‘q', len(lib()) == 7, len(lib()))

        # --- suratga olish kunlari bo'yicha ustunlar (7 kun emas)
        c = cols(pg, d(M))
        ck('shu hafta: 3 ta ustun — suratga olish kunlari (Se, Pa, Sh)', len(c) == 3 and c[0].startswith('🎬 Se') and c[1].startswith('🎬 Pa') and c[2].startswith('🎬 Sh'), c)
        ck('ustun sarlavhasida topshirish sanasi', (M - timedelta(6)).strftime('%d.%m') in c[0] and (M - timedelta(2)).strftime('%d.%m') in c[2], c)
        cards = pg.evaluate("ws=>[...document.querySelectorAll(`.cp-week[data-cp-weekview='${ws}'] .cp-day`)].map(x=>[...x.querySelectorAll('.cp-card')].map(c=>c.dataset.cpOpen))", d(M))
        ck('kartalar topshirish kuniga qarab joylashgan', cards == [['c1', 'c2'], ['c3'], ['c4']], cards)
        ctext = pg.evaluate("()=>document.querySelector('.cp-card[data-cp-open=c3]')?.textContent.replace(/\\s+/g,' ')||''")
        ck('kartada joylash sanasi qoladi', ('Joylash: Pa ' + (M + timedelta(3)).strftime('%d.%m')) in ctext, ctext)
        late = pg.evaluate("()=>document.querySelector('.cp-card[data-cp-open=b2]')?.textContent||''")
        ck('o‘tgan haftaning suratga olinmagan videosida «kechikdi» belgisi', 'kechikdi' in late, late)

        # --- joylanganlar statusi
        s = wsum(pg, d(M))
        ck('hafta hisobida «Joylandi 1/4»', 'Joylandi 1/4' in s, s)
        jt = pg.evaluate("()=>document.querySelector('.cp-card[data-cp-open=c2]')?.textContent.replace(/\\s+/g,' ')||''")
        ck('joylangan kartada joylangan sana', '✅ Joylandi' in jt, jt)

        if SHOT:
            pg.screenshot(path=os.path.join(SHOT, 'cp_open.png'), full_page=True)

        # --- «Qabul qilish» kutubxonaga qo'shmaydi
        pg.click('[data-cp-accept=c3]')
        pg.wait_for_timeout(300)
        ck('«Qabul qilish»: holat «Qabul qilindi», kutubxonaga qo‘shilmadi', item(pg, 'c3')['status'] == 'Qabul qilindi' and not item(pg, 'c3').get('videoId') and len(lib()) == 7, [item(pg, 'c3').get('status'), len(lib())])
        ck('«Qaysi video?» ro‘yxatida qabul qilingan (joylanmagan) video yo‘q', not pg.evaluate("()=>NAVideos.list(false).some(v=>v.contentItemId==='c3'||v.contentItemId==='c1')"))

        # --- Yuborildi kartasida «Joylash» yo'q
        pg.click('.cp-card[data-cp-open=c4]')
        pg.wait_for_timeout(200)
        ck('«Yuborildi» video oynasida «Joylash» tugmasi yo‘q', pg.locator('dialog[open] [data-cp-post]').count() == 0)
        pg.evaluate("()=>document.querySelector('dialog[open]').close()")
        pg.wait_for_timeout(150)

        # --- «Qabul qilindi» oynasi: Yopish yonida Joylash
        pg.click('.cp-card[data-cp-open=c1]')
        pg.wait_for_timeout(200)
        btns = pg.evaluate("()=>[...document.querySelectorAll('dialog[open] footer button')].map(b=>b.textContent.trim())")
        ck('«Qabul qilindi» oynasida «📤 Joylash» tugmasi «Yopish» yonida', len(btns) >= 2 and '📤 Joylash' in btns and btns.index('📤 Joylash') == btns.index('Yopish') - 1, btns)
        if SHOT:
            pg.screenshot(path=os.path.join(SHOT, 'cp_dialog.png'))
        # ilovaning o'z tasdiqlash oynasi (window.confirm o'rniga): «Bekor qilish» / «Ha, tasdiqlayman»
        pg.click('dialog[open] [data-cp-post]')
        pg.wait_for_timeout(200)
        cm = pg.evaluate("()=>[...document.querySelectorAll('dialog[open]')].map(d=>d.textContent).find(t=>t.includes('Ha, tasdiqlayman'))||''")
        ck('«Joylash» bosilganda tasdiqlash so‘raladi', 'joylandimi' in cm, cm)
        pg.click('dialog[open] [data-n]')
        pg.wait_for_timeout(200)
        ck('tasdiqlash bekor qilinsa — holat o‘zgarmaydi', item(pg, 'c1')['status'] == 'Qabul qilindi')
        pg.click('dialog[open] [data-cp-post]')
        pg.wait_for_timeout(200)
        pg.click('dialog[open] [data-y]')
        pg.wait_for_timeout(300)
        x = item(pg, 'c1')
        ck('«Joylash» bosilsa video «Joylandi» bo‘ladi', x['status'] == 'Joylandi', x.get('status'))
        ck('joylangan vaqt va kim belgilagani yoziladi', bool(x.get('postedAt')) and x.get('postedBy') == 'Test Direktor', {k: x.get(k) for k in ('postedAt', 'postedBy')})
        ck('tarixga yoziladi', any('Joylandi' in (l.get('text') or '') for l in x.get('log', [])), x.get('log'))
        ck('oyna yopildi', pg.locator('dialog[open]').count() == 0)
        s = wsum(pg, d(M))
        ck('hafta hisobi yangilandi: «Joylandi 2/4»', 'Joylandi 2/4' in s, s)
        v1 = [v for v in lib() if v.get('contentItemId') == 'c1']
        ck('«Joylash» → video kutubxonaga tushdi, sana = bugun (haqiqiy joylangan kun)', len(v1) == 1 and v1[0]['date'] == TZ and v1[0].get('title') == 'Video c1' and len(lib()) == 8, v1)
        ck('reja yozuvi shu videoga bog‘landi', v1 and item(pg, 'c1').get('videoId') == v1[0]['id'])
        ck('«Qaysi video?» ro‘yxatida endi bor', pg.evaluate("()=>NAVideos.list(false).some(v=>v.contentItemId==='c1')"))

        # --- eski haftaning oxirgi videosi joylansa → hafta arxivga tushadi
        pg.click('.cp-card[data-cp-open=a2]')
        pg.wait_for_timeout(200)
        pg.click('dialog[open] [data-cp-post]')
        pg.wait_for_timeout(200)
        pg.click('dialog[open] [data-y]')
        pg.wait_for_timeout(300)
        va = [v for v in lib() if v.get('contentItemId') == 'a2']
        ck('eski qoida bilan kutubxonada bor video: dublikat yo‘q, sanasi joylangan kunga yangilandi', len(va) == 1 and va[0]['id'] == 'vOld' and va[0]['date'] == TZ and len(lib()) == 8, va)
        ck('qo‘lda qo‘shilgan video o‘zgarmadi', any(v['id'] == 'vMan' and v['date'] == '2026-01-01' for v in lib()))
        secs = pg.evaluate(SECTIONS)
        ck('hammasi joylangach 2 hafta oldingi hafta ochiq ro‘yxatdan chiqdi', d(M - timedelta(14)) not in secs, secs)
        arch = pg.evaluate("()=>[...document.querySelectorAll('[data-cp-week] option')].map(o=>o.value)")
        ck('va arxivga tushdi', d(M - timedelta(14)) in arch, arch)
        ck('suratga olinmagan videosi bor o‘tgan hafta hali ochiq', d(M - timedelta(7)) in secs, secs)

        # --- arxivdagi haftani ochish
        pg.select_option('[data-cp-week]', d(M - timedelta(21)))
        pg.wait_for_timeout(300)
        secs = pg.evaluate(SECTIONS)
        ck('arxivdan tanlangan hafta ko‘rinadi', secs == [d(M - timedelta(21))], secs)
        s = wsum(pg, d(M - timedelta(21)))
        ck('arxiv haftasi: «Joylandi 2/2» va «Arxiv» belgisi', 'Joylandi 2/2' in s and 'Arxiv' in s, s)
        ck('arxivda buyurtma formasi yo‘q', pg.locator('[data-cp-form]').count() == 0)
        pg.select_option('[data-cp-week]', 'open')
        pg.wait_for_timeout(300)
        ck('«Ochiq haftalar»ga qaytish', d(M) in pg.evaluate(SECTIONS))

        # --- reja yo'q bo'sh hafta va keyingi hafta qoralamasi ham ochiq ro'yxatda
        pg.evaluate("nw=>{const p=JSON.parse(localStorage.getItem('newActionContentPlanV1'));p.weeks.push({id:'wN',weekStart:nw,status:'Qoralama',order:{posts:1,reels:0}});p.items.push({id:'n1',weekId:'wN',kind:'post',n:1,title:'Qoralama 1',status:'Qoralama',dueDate:'',publishDate:nw});localStorage.setItem('newActionContentPlanV1',JSON.stringify(p));window.dispatchEvent(new CustomEvent('na:content-plan-changed'))}", d(NW))
        pg.wait_for_timeout(300)
        secs = pg.evaluate(SECTIONS)
        ck('keyingi hafta qoralamasi tepada, buyurtma formasi o‘rnida', secs and secs[0] == d(NW) and pg.locator('[data-cp-form]').count() == 0, secs)
        ck('qoralama haftada «Tasdiqlash» tugmasi hafta id bilan', pg.locator('[data-cp-approve=wN]').count() == 1)
        c = cols(pg, d(NW))
        ck('sanasiz video «Sanasiz» ustunida', any('Sanasiz' in x for x in c), c)
        ck('JS xato yo‘q', not errs, errs)
        ctx.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
