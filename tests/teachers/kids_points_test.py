"""Kids/Rus/Turk kunlik reyting bali: oddiy raqam katagi (ro'yxat emas), 35 dan katta son yozilmaydi; ball faqat davomatda
«keldi/kechikdi» belgilangan o'quvchiga; dars tugagach 10 daqiqada ball qo'yilmasa bildirishnoma (qo'ng'iroqcha + ekrandagi xabar). Soxta ma'lumot.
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
D1 = (TK - datetime.timedelta(days=2)).strftime('%Y-%m-%d')
D2 = (TK - datetime.timedelta(days=1)).strftime('%Y-%m-%d')
ALL = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:500]))
    if not cond:
        fails.append(name)


def seed(direction, book, gtime='00:00', start=None, marks1=None, marks2=None):
    reg = {'list': [{'id': 'T-1', 'name': 'Test Ustoz', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'phone': '+998 90 706 24 21', 'branch': '26-mikrorayon',
                     'pin': '1110', 'status': 'Faol', 'v': 1, 'directions': [direction]}], 'history': []}
    st = start or START
    g = {'days': ALL, 'name': 'KG-1', 'room': '1-xona', 'time': gtime, 'duration': 60, 'price': 480000, 'branch': '26-mikrorayon', 'course': 'X',
         'status': 'Faol', 'teacher': 'Test Ustoz', 'teacherId': 'T-1', 'capacity': 12, 'direction': direction, 'startDate': st,
         'endDate': '2027-10-06', 'book': book, 'klevel': 1, 'kmod': 1}
    # p1: START va D2 da keldi, D1 da davomat yo'q, bugun kechikdi; p2: START da keldi, bugun kelmadi
    m1 = marks1 if marks1 is not None else {START: 'present', D2: 'present', TODAY: 'late'}
    m2 = marks2 if marks2 is not None else {START: 'present', TODAY: 'absent'}
    sh = {'groups': [g], 'people': [{'id': 'p1', 'name': 'Ali Bir'}, {'id': 'p2', 'name': 'Vali Ikki'}],
          'enrollments': [{'id': 'e1', 'group': 'KG-1', 'joined': st, 'status': 'Faol', 'personId': 'p1', 'balance': 0, 'marks': m1},
                          {'id': 'e2', 'group': 'KG-1', 'joined': st, 'status': 'Faol', 'personId': 'p2', 'balance': 0, 'marks': m2}],
          'events': [], 'marketingShares': {}}
    return {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': reg, 'newActionDirectorSharedV1': sh, 'newActionKidsV1': {'grades': [], 'daily': {}}}


def init_js(s):
    return ("(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,typeof seed[k]==='string'?seed[k]:JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}}catch(e){}})()") % json.dumps(s)


def notes_text(pg):
    pg.locator('.mm-bell').first.click()
    pg.wait_for_timeout(400)
    txt = pg.locator('dialog[open]').last.inner_text()
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(200)
    return txt


def login(br, sd):
    ctx = br.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.add_init_script(init_js(sd))
    pg.goto(f'http://127.0.0.1:{PORT}/teacher.html')
    pg.wait_for_timeout(2500)
    pg.fill('input[name=phone]', '90 706 24 21')
    pg.fill('input[name=pin]', '1110')
    pg.locator('button:visible:has-text("Kirish")').first.click()
    pg.wait_for_timeout(3000)
    return pg


KD = lambda pid, d: f'input[data-kd="{pid}|{d}"]'
DAILY = "()=>JSON.parse(localStorage.getItem('newActionKidsV1')).daily||{}"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    try:
        for direction, book in [('Turk tili', 'Turk tili'), ('Kids', 'Go Getter')]:
            pg = login(br, seed(direction, book))
            # ekrandagi xabar (10 daqiqadan oshgan, davomat qilingan, ball qo'yilmagan darslar)
            ck(direction + ': ekranda bildirishnoma chiqdi', pg.locator('.k-alert').count() == 1 and 'reyting bali qo‘yilmagan' in pg.locator('.k-alert').inner_text(), pg.locator('body').inner_text()[:200])
            txt = notes_text(pg)
            ck(direction + ': qo‘ng‘iroqchada guruh nomi va ball eslatmasi', 'KG-1 — reyting bali qo‘yilmagan' in txt and '0–35' in txt, txt[:400])
            # davomat qilinmagan D1 eslatmada yo'q
            ck(direction + ': davomat qilinmagan kun eslatmada yo‘q', (D1[8:] + '.' + D1[5:7]) not in txt, txt[:400])
            pg.locator('.k-alert [data-kal-go]').click()
            pg.wait_for_timeout(800)
            body = pg.locator('#sp-view').inner_text()
            ck(direction + ': «Ball qo‘yish» Reyting ballarini ochdi', 'Reyting ballari' in body and 'maksimum 35' in body, body[:300])
            # katak — oddiy matn katagi, ro'yxat emas
            tag = pg.evaluate("s=>{const e=document.querySelector(s);return e&&[e.tagName,e.type]}", KD('p1', D2))
            ck(direction + ': ball katagi oddiy raqam katagi (ro‘yxat emas)', tag == ['INPUT', 'text'], tag)
            dis = lambda pid, d: pg.evaluate("s=>{const e=document.querySelector(s);return e?e.disabled:null}", KD(pid, d))
            ck(direction + ': davomat qilinmagan kunga ball qo‘yib bo‘lmaydi', dis('p1', D1) is True, dis('p1', D1))
            ck(direction + ': kelmagan o‘quvchiga ball qo‘yib bo‘lmaydi', dis('p2', TODAY) is True, dis('p2', TODAY))
            ck(direction + ': keldi/kechikdi kunlari ochiq', dis('p1', D2) is False and dis('p1', TODAY) is False and dis('p2', START) is False)
            # 35 dan katta son yozilmaydi
            pg.locator(KD('p1', D2)).click()
            pg.keyboard.type('40')
            v40 = pg.locator(KD('p1', D2)).input_value()
            ck(direction + ': «40» yozib bo‘lmaydi (4 qoladi)', v40 == '4', v40)
            pg.locator(KD('p1', D2)).fill('')
            pg.locator(KD('p1', D2)).click()
            pg.keyboard.type('3a6')
            v36 = pg.locator(KD('p1', D2)).input_value()
            ck(direction + ': harf va 36 yozilmaydi (3 qoladi)', v36 == '3', v36)
            pg.locator(KD('p1', D2)).fill('')
            pg.locator(KD('p1', D2)).click()
            pg.keyboard.type('35')
            ck(direction + ': 35 yoziladi', pg.locator(KD('p1', D2)).input_value() == '35')
            # yashirincha yopiq katakka qiymat qo'yilsa ham saqlanmaydi
            pg.evaluate("s=>{const e=document.querySelector(s);e.disabled=false;e.value='20'}", KD('p1', D1))
            for pid, d in [('p1', START), ('p1', TODAY), ('p2', START)]:
                pg.locator(KD(pid, d)).fill('30')
            pg.locator('[data-kdsave]').click()
            pg.wait_for_timeout(600)
            dl = pg.evaluate(DAILY)
            ck(direction + ': ballar saqlandi', dl.get('p1', {}).get(D2) == 35 and dl.get('p1', {}).get(TODAY) == 30 and dl.get('p2', {}).get(START) == 30, dl)
            ck(direction + ': davomatsiz kunga ball saqlanmadi', D1 not in dl.get('p1', {}), dl)
            txt = notes_text(pg)
            ck(direction + ': ball qo‘yilgach eslatma yo‘qoldi', 'reyting bali qo‘yilmagan' not in txt, txt[:300])
            ck(direction + ': JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
        # 10 daqiqa qoidasi: dars 5 daqiqa oldin tugagan — hali eslatma yo'q; 11 daqiqa oldin — bor
        for ago, want in [(5, False), (11, True)]:
            t0 = TK - datetime.timedelta(minutes=60 + ago)
            if t0.strftime('%Y-%m-%d') != TODAY:
                print('SKIP 10 daqiqa testi (yarim tun)'); break
            pg = login(br, seed('Kids', 'Go Getter', gtime=t0.strftime('%H:%M'), start=TODAY, marks1={TODAY: 'present'}, marks2={TODAY: 'absent'}))
            txt = notes_text(pg)
            got = 'reyting bali qo‘yilmagan' in txt
            ck(f'Kids: dars tugaganiga {ago} daqiqa — eslatma {"bor" if want else "yo‘q"}', got == want and (pg.locator('.k-alert').count() == 1) == want, txt[:300])
            ck(f'Kids ({ago} daq): JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
    finally:
        br.close()
        srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
