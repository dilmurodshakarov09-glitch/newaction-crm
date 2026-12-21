"""Kids/Rus/Turk kunlik reyting bali: maksimum 35; dars tugagach ball qo'yilmasa ustoz bildirishnomasida
guruh nomi va «reyting bali qo'yilmagan» chiqadi, ball qo'yilgach yo'qoladi. Soxta ma'lumot.
Ishga tushirish:  python3 tests/teachers/kids_points_test.py"""
import json, os, subprocess, time, datetime
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8796
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []
TK = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5)
TODAY = TK.strftime('%Y-%m-%d')
START = (TK - datetime.timedelta(days=3)).strftime('%Y-%m-%d')
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def seed(direction, book):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': [direction]}], 'history': []}
    g = {'days': ALL, 'name': 'KG-1', 'room': '1-xona', 'time': '00:00', 'duration': 60, 'price': 480000, 'branch': '26-mikrorayon', 'course': 'X',
         'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction, 'startDate': START,
         'endDate': '2027-10-06', 'book': book, 'klevel': 1, 'kmod': 1}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Ali Bir'}, {'id': 'p2', 'name': 'Vali Ikki'}],
          'enrollments': [{'id': 'e1', 'group': 'KG-1', 'joined': START, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': {}},
                          {'id': 'e2', 'group': 'KG-1', 'joined': START, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': {TODAY: 'absent'}}],
          'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh, 'newActionKidsV1': {'grades': [], 'daily': {}}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def notes_text(pg):
    pg.locator('.mm-bell').first.click()
    pg.wait_for_timeout(400)
    txt = pg.locator('dialog[open]').last.inner_text()
    return txt


with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for direction, book in [('Turk tili', 'Turk tili'), ('Kids', 'Go Getter')]:
            ctx = br.new_context(viewport={'width': 390, 'height': 844})
            pg = ctx.new_page()
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
            pg.add_init_script(init_js(seed(direction, book)))
            pg.goto(f'http://127.0.0.1:{PORT}/teacher.html')
            pg.wait_for_timeout(2500)
            pg.fill('input[name=phone]', '90 706 24 21')
            pg.fill('input[name=pin]', '1110')
            pg.locator('button:visible:has-text("Kirish")').first.click()
            pg.wait_for_timeout(2500)
            txt = notes_text(pg)
            ck(direction + ': bildirishnomada guruh nomi va ball eslatmasi', 'KG-1 — reyting bali qo‘yilmagan' in txt and '0–35' in txt, txt[:400])
            # bildirishnoma bosilsa Reyting ballari bo'limi ochiladi
            pg.locator('dialog[open] .mm-nt', has_text='reyting bali').first.click()
            pg.wait_for_timeout(800)
            body = pg.locator('#sp-view').inner_text()
            ck(direction + ': bosilganda Reyting ballari ochildi', 'Reyting ballari' in body and 'maksimum 35' in body, body[:300])
            # ball faqat ro'yxatdan: 0..35, 36 tanlovi yo'q
            opts = pg.evaluate("()=>{const el=document.querySelector('[data-kd^=\"p1|\"]:not([disabled])');return {tag:el.tagName,vals:[...el.options].map(o=>o.value)}}")
            ck(direction + ': ball tanlovi 0–35 (36 yo‘q)', opts['tag'] == 'SELECT' and opts['vals'] == [''] + [str(i) for i in range(36)], opts)
            pg.evaluate("()=>{const el=document.querySelector('[data-kd^=\"p1|\"]:not([disabled])');el.value='36'}")
            pg.locator('[data-kdsave]').click()
            pg.wait_for_timeout(500)
            k = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionKidsV1'))")
            ck(direction + ': 36 ball saqlanmaydi', not (k.get('daily') or {}).get('p1'), k)
            # barcha o'tgan darslarga 35 (faqat p1; p2 bugun absent, lekin oldingi kunlarga ham kerak)
            pg.evaluate("()=>document.querySelectorAll('[data-kd]:not([disabled])').forEach(el=>{el.value='35'})")
            pg.locator('[data-kdsave]').click()
            pg.wait_for_timeout(600)
            k = pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionKidsV1'))")
            ck(direction + ': 35 ball saqlandi', 35 in (k.get('daily') or {}).get('p1', {}).values(), k)
            txt = notes_text(pg)
            ck(direction + ': ball qo‘yilgach eslatma yo‘qoldi', 'reyting bali qo‘yilmagan' not in txt, txt[:300])
            pg.keyboard.press('Escape')
            # bugun yo'q bo'lgan o'quvchiga ball shart emas: p2 bugungi qiymatini o'chirib tekshiramiz
            pg.evaluate("()=>{const k=JSON.parse(localStorage.getItem('newActionKidsV1'));const t=Object.keys(k.daily.p2||{}).sort().pop();if(k.daily.p2)delete k.daily.p2['%s'];localStorage.setItem('newActionKidsV1',JSON.stringify(k))}" % TODAY)
            txt = notes_text(pg)
            ck(direction + ': kelmagan o‘quvchi uchun eslatma chiqmaydi', 'reyting bali qo‘yilmagan' not in txt, txt[:300])
            ck(direction + ': JS xato yo‘q', not errs, errs)
            ctx.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
