"""Mobilograf paneli (mobilograf.html) testi — telefon o'lchami, soxta Supabase (haqiqiy bazaga ulanmaydi).
Ishga tushirish:  python3 tests/mobilograf/ui_test.py

Tekshiradi: «Bugun» (bugun suratga olinadiganlar), kechikayotgan videolar (qizil, yonib-o'chadi),
har ish kuni uchun sana nomli papka, «Topshirilgan videolar» (post/reels alohida, topshirilgan sana papkalari,
Toshkent vaqti), «Qoldi» (nechta video qolgani), papka holati yangilanishdan keyin saqlanishi, karta amallari,
«Oylik»: Tasdiqlangan oylik / Bonus / Jarima / Avans / Qoldi."""
import json, os, subprocess, time
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PORT = 8786
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(name, cond, extra=''):
    print(('OK   ' if cond else 'FAIL ') + name, ('' if cond else str(extra)[:700]))
    if not cond:
        fails.append(name)


T = '2026-12-24'  # Payshanba


def it(i, kind, n, title, due, pub, status, **o):
    d = {'id': i, 'kind': kind, 'n': n, 'title': title, 'dueDate': due, 'publishDate': pub, 'platform': 'Instagram', 'status': status,
         'drive': '', 'returnNote': '', 'scenes': [{'shot': 'Sinf', 'say': 'Salom', 'onscreen': 'NEW ACTION'}], 'caption': 'cap ' + i, 'hashtags': ['#na'],
         'submittedAt': '', 'postedAt': ''}
    d.update(o)
    return d


ITEMS = [
    it('a1', 'reels', 1, 'Kechikkan reels', '2026-12-22', '2026-12-28', 'Yuborildi'),
    it('a2', 'post', 1, 'Kechikkan post', '2026-12-23', '2026-12-29', 'Suratga olinmoqda'),
    it('a3', 'reels', 2, 'Bugungi reels A', T, '2026-12-29', 'Yuborildi'),
    it('a4', 'reels', 3, 'Bugungi reels B', T, '2026-12-30', 'Suratga olinmoqda'),
    it('a5', 'reels', 4, 'Juma reelsi', '2026-12-25', '2026-12-31', 'Yuborildi'),
    it('a6', 'post', 2, 'Shanba posti', '2026-12-26', '2027-01-01', 'Yuborildi'),
    it('a7', 'reels', 5, 'Shanba reelsi', '2026-12-26', '2027-01-02', 'Yuborildi'),
    it('a8', 'reels', 6, 'Qaytarilgan reels', '2026-12-23', '2026-12-29', 'Qaytarildi', returnNote='Ovoz past, qayta oling', drive='https://drive.google.com/r'),
    it('s1', 'reels', 7, 'Topshirilgan 1', '2026-12-23', '2026-12-28', 'Tekshiruvda', submittedAt='2026-12-23T07:00:00.000Z', drive='https://drive.google.com/1'),
    it('s2', 'post', 3, 'Topshirilgan post', '2026-12-23', '2026-12-30', 'Qabul qilindi', submittedAt='2026-12-22T20:30:00.000Z', drive='https://drive.google.com/2'),
    it('s3', 'reels', 8, 'Joylangan reels', '2026-12-19', '2026-12-21', 'Joylandi', submittedAt='2026-12-21T10:00:00.000Z', drive='https://drive.google.com/3'),
    it('s4', 'reels', 9, 'Bugun joylanadigan', '2026-12-22', T, 'Qabul qilindi', submittedAt='2026-12-22T05:00:00.000Z', drive='https://drive.google.com/4'),
    it('s5', 'reels', 10, 'Sanasiz topshirilgan', '2026-12-20', '2026-12-27', 'Tekshiruvda', drive='https://drive.google.com/5'),
]

SAL = {
    '2026-12': {'month': '2026-12', 'hidden': False, 'fixed': 4000000, 'approved': 4000000, 'reward': 330000, 'penalty': 50000,
                'adjustments': [{'kind': 'bonus', 'amount': 200000, 'reason': 'Reels 100k ko‘rildi', 'date': '2026-12-10', 'by': 'Direktor'},
                                {'kind': 'fine', 'amount': 50000, 'reason': 'Kechikish', 'date': '2026-12-11', 'by': 'Filial menejeri'}],
                'advances': [{'date': '2026-12-05', 'amount': 500000, 'branch': '26-mikrorayon', 'by': 'Direktor'}, {'date': '2026-12-08', 'amount': 300000, 'branch': '21-mikrorayon', 'by': 'Filial menejeri'}],
                'advanceTotal': 800000, 'paid': 0, 'remaining': 3480000, 'state': 'tasdiqlangan', 'accrued': 4280000},
    '2026-11': {'month': '2026-11', 'hidden': False, 'fixed': 4000000, 'approved': None, 'reward': 100000, 'penalty': 0, 'adjustments': [],
                'advances': [], 'advanceTotal': 0, 'paid': 0, 'remaining': 4100000, 'state': 'ochiq', 'accrued': None},
    '2026-10': {'month': '2026-10', 'hidden': False, 'fixed': 4000000, 'approved': 2400000, 'reward': 0, 'penalty': 0, 'adjustments': [],
                'advances': [], 'advanceTotal': 0, 'paid': 2400000, 'remaining': 0, 'state': 'yopilgan', 'accrued': 2400000},
    '2026-09': {'month': '2026-09', 'hidden': True},
}

FAKE = r"""
(()=>{const S=window.__S={user:'mob',calls:[],items:__ITEMS__,sal:__SAL__,today:'__T__',folder:__FOLDER__};
 const P={mob:{id:'u-mob',full_name:'Shahlo Karimova',phone:'+998931112030',role:'marketing',position:'Mobilograf',active:true}};
 const MOVES={start:[['Yuborildi','Qaytarildi'],'Suratga olinmoqda'],submit:[['Suratga olinmoqda','Qaytarildi'],'Tekshiruvda'],posted:[['Qabul qilindi'],'Joylandi']};
 const E=(m)=>({data:null,error:{message:'x',context:{json:async()=>({error:m})}}});
 const client={auth:{getUser:async()=>({data:{user:S.user?{id:P[S.user].id}:null}}),getSession:async()=>({data:{session:S.user?{a:1}:null}}),
   signInWithPassword:async()=>({error:{message:'Invalid login credentials'}}),signOut:async()=>{S.user=null;return {}}},
  from:()=>({select:()=>({eq:()=>({maybeSingle:async()=>({data:S.user?P[S.user]:null})})})}),
  functions:{invoke:async(name,{body})=>{S.calls.push([name,body]);if(name!=='content-plan')return E('wrong fn');
   if(body.action==='list')return {data:{me:{id:'MK-01',name:'Shahlo Karimova'},today:S.today,folder:S.folder,items:JSON.parse(JSON.stringify(S.items))}};
   if(body.action==='salary'){const r=S.sal[body.month];return {data:r||{month:body.month,hidden:false,fixed:4000000,approved:null,reward:0,penalty:0,adjustments:[],advances:[],advanceTotal:0,paid:0,remaining:4000000,state:'ochiq'}}}
   const mv=MOVES[body.action];const it=S.items.find(i=>i.id===body.id);if(!mv||!it)return E('Senariy topilmadi.');if(!mv[0].includes(it.status))return E('Bu amal holatida mumkin emas.');
   if(body.action==='submit'){it.drive=body.drive;it.submittedAt='2026-12-24T06:00:00.000Z'}it.status=mv[1];return {data:{ok:true,item:it}}}}};
 window.supabase={createClient:()=>client};
})();
"""


FOLDER = 'https://drive.google.com/drive/folders/TEST-FOLDER-1'


def fake(items=ITEMS, folder=FOLDER):
    return FAKE.replace('__ITEMS__', json.dumps(items)).replace('__SAL__', json.dumps(SAL)).replace('__T__', T).replace('__FOLDER__', json.dumps(folder))


def txt(pg, sel):
    loc = pg.locator(sel)
    return ' '.join((loc.first.text_content() or '').split()) if loc.count() else ''


def titles(pg, sel):
    return [t.strip() for t in pg.locator(sel + ' [data-open] b').all_text_contents()]


def shot(pg, name):  # SHOT_DIR=/yo'l berilsa skrinshot saqlanadi
    if os.environ.get('SHOT_DIR'):
        pg.screenshot(path=os.path.join(os.environ['SHOT_DIR'], 'mobilograf_' + name + '.png'), full_page=True)


def page(br, items=ITEMS, folder=FOLDER, now=datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)):
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('dialog', lambda d: d.accept())
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    pg.clock.set_fixed_time(now)  # oy ro'yxati shu sanadan
    pg.add_init_script(fake(items, folder))
    pg.goto(f'http://127.0.0.1:{PORT}/mobilograf.html')
    pg.wait_for_selector('#mb-app:not([hidden])', timeout=8000)
    pg.wait_for_timeout(400)
    return ctx, pg, errs


def run_week(br):
    print('--- Videolar')
    ctx, pg, errs = page(br)
    sm = txt(pg, '.sum')
    dv = pg.locator('#mb-week #mb-drive')
    ck('Drive papka tugmasi ko‘rinadi', dv.count() == 1 and dv.is_visible() and 'Drive' in txt(pg, '#mb-drive'), txt(pg, '#mb-drive'))
    ck('Drive tugmasi serverdan kelgan havolani yangi oynada ochadi', dv.count() == 1 and dv.get_attribute('href') == FOLDER and dv.get_attribute('target') == '_blank' and 'noopener' in (dv.get_attribute('rel') or ''), str(dv.count() and [dv.get_attribute('href'), dv.get_attribute('target'), dv.get_attribute('rel')]))
    ck('xulosa: jami 13, topshirilgan 5, qoldi 8', '13' in sm and '5' in sm and '8' in sm and 'qoldi' in sm.lower(), sm)
    # kechikayotganlar
    al = pg.locator('#mb-late-alert')
    ck('kechikish ogohlantirishi chiqdi (2 ta video)', al.count() == 1 and '2 ta video' in al.inner_text(), al.inner_text() if al.count() else '')
    anim = pg.evaluate("()=>{const a=document.getElementById('mb-late-alert');return a?getComputedStyle(a).animationName:''}")
    ck('ogohlantirish yonib-o‘chadi (CSS animatsiya)', anim not in ('', 'none'), anim)
    bg = pg.evaluate("()=>{const a=document.getElementById('mb-late-alert');return a?getComputedStyle(a).backgroundColor:''}")
    ck('ogohlantirish qizil', bg.startswith('rgb(') and int(bg[4:].split(',')[0]) > 150, bg)
    ck('«Kechikayotgan videolar» papkasi: a1, a2', sorted(titles(pg, '[data-sec=late]')) == ['Kechikkan post', 'Kechikkan reels'], titles(pg, '[data-sec=late]'))
    ck('kechikayotgan papka ochiq', pg.evaluate("()=>document.querySelector('[data-sec=late]')?.open===true"))
    ck('kechikkan kun soni yozilgan', '2 kun' in txt(pg, '[data-sec=late]') and '1 kun' in txt(pg, '[data-sec=late]'), txt(pg, '[data-sec=late]'))
    # bugun
    ck('«Bugun» papkasi: sana 24.12 va 2 ta video', '24.12' in txt(pg, '[data-sec=today] summary') and sorted(titles(pg, '[data-sec=today]')) == ['Bugungi reels A', 'Bugungi reels B'], txt(pg, '[data-sec=today]'))
    ck('«Bugun» ochiq', pg.evaluate("()=>document.querySelector('[data-sec=today]')?.open===true"))
    # sana papkalari
    days = pg.evaluate("()=>[...document.querySelectorAll('[data-day]')].map(e=>e.dataset.day)")
    ck('har ish kuni uchun sana papkasi (faqat kelgusi kunlar)', days == ['2026-12-25', '2026-12-26'], days)
    ck('papka nomi: sana + hafta kuni', '25.12' in txt(pg, '[data-day="2026-12-25"] summary') and 'Juma' in txt(pg, '[data-day="2026-12-25"] summary'), txt(pg, '[data-day="2026-12-25"] summary'))
    ck('26.12 papkasida 2 ta video (post + reels)', sorted(titles(pg, '[data-day="2026-12-26"]')) == ['Shanba posti', 'Shanba reelsi'], titles(pg, '[data-day="2026-12-26"]'))
    ck('sana papkalari yopiq turadi', pg.evaluate("()=>[...document.querySelectorAll('[data-day]')].every(e=>!e.open)"))
    # qaytarilgan / bugun joylash
    ck('qaytarilgan video direktor izohi bilan', 'Qaytarilgan reels' in txt(pg, '[data-sec=ret]') and 'Ovoz past' in txt(pg, '[data-sec=ret]'), txt(pg, '[data-sec=ret]'))
    ck('bugun joylash: s4', titles(pg, '[data-sec=post]') == ['Bugun joylanadigan'], titles(pg, '[data-sec=post]'))
    # topshirilgan
    ds = txt(pg, '[data-sec=done] > summary')
    ck('«Topshirilgan videolar»: post 1, reels 4 alohida', 'Post: 1' in ds and 'Reels: 4' in ds, ds)
    subs = pg.evaluate("()=>[...document.querySelectorAll('[data-sec=done] [data-sub]')].map(e=>e.dataset.sub)")
    ck('topshirilgan sana papkalari (yangisi tepada, Toshkent vaqti)', subs == ['2026-12-23', '2026-12-22', '2026-12-21', '2026-12-20'], subs)
    ck('23.12 papkasi: s1 + s2 (20:30Z = Toshkent 01:30, 23.12)', sorted(titles(pg, '[data-sub="2026-12-23"]')) == ['Topshirilgan 1', 'Topshirilgan post'], titles(pg, '[data-sub="2026-12-23"]'))
    ck('23.12 papka nomida post/reels soni', '1 post' in txt(pg, '[data-sub="2026-12-23"] summary') and '1 reels' in txt(pg, '[data-sub="2026-12-23"] summary'), txt(pg, '[data-sub="2026-12-23"] summary'))
    ck('topshirilgan video holati ko‘rinadi', 'Tekshiruvda' in txt(pg, '[data-sub="2026-12-23"]') and 'Joylandi' in txt(pg, '[data-sub="2026-12-21"]'))
    # qoldi
    lt = txt(pg, '[data-sec=left]')
    ck('«Qoldi»: 8 ta (post 2, reels 6)', '8' in txt(pg, '[data-sec=left] > summary') and 'Post: 2' in lt and 'Reels: 6' in lt, lt)
    ck('«Qoldi» ichida kunlar bo‘yicha soni', 'Kechikkan' in lt and '25.12' in lt and '26.12' in lt, lt)
    # papka holati saqlanadi + karta amali
    pg.locator('[data-day="2026-12-26"] > summary').click()
    pg.locator('[data-day="2026-12-25"] > summary').click()
    pg.wait_for_timeout(150)
    pg.locator('[data-day="2026-12-25"] [data-open]').first.click()
    pg.wait_for_timeout(250)
    ck('karta ochildi', pg.locator('#mb-card[open]').count() == 1)
    pg.locator('#mb-card [data-act=start]').click()
    pg.wait_for_timeout(600)
    ck('amal yuborildi (start)', pg.evaluate("()=>__S.calls.some(c=>c[1].action==='start'&&c[1].id==='a5')"))
    pg.evaluate("()=>{const d=document.getElementById('mb-card');if(d.open)d.close()}")
    pg.wait_for_timeout(200)
    ck('yangilangandan keyin ochilgan papkalar ochiq qoldi', pg.evaluate("()=>['2026-12-25','2026-12-26'].every(d=>document.querySelector('[data-day=\"'+d+'\"]')?.open===true)"))
    ck('yopiq papka yopiq qoldi (Qoldi)', pg.evaluate("()=>document.querySelector('[data-sec=left]')?.open===false"))
    ck('a5 holati yangilandi', 'Suratga olinmoqda' in txt(pg, '[data-day="2026-12-25"]'), txt(pg, '[data-day="2026-12-25"]'))
    # topshirish: Bugungi reels B -> topshirilganlarga o'tadi
    pg.locator('[data-sec=today] [data-open="a4"]').click(); pg.wait_for_timeout(250)
    cf = pg.locator('#mb-card [data-folder]')
    ck('topshirish kartasida Drive papka havolasi', cf.count() == 1 and cf.get_attribute('href') == FOLDER and cf.get_attribute('target') == '_blank', str(cf.count()))
    shot(pg, 'card_submit')
    pg.locator('#mb-card [name=drive]').fill('https://drive.google.com/file/d/zz/view')
    pg.locator('#mb-card [data-act=submit]').click(); pg.wait_for_timeout(700)
    ck('topshirilgach «Bugun»dan chiqdi', titles(pg, '[data-sec=today]') == ['Bugungi reels A'], titles(pg, '[data-sec=today]'))
    ck('topshirilgach 24.12 papkasida (bugun topshirilgan)', 'Bugungi reels B' in titles(pg, '[data-sub="2026-12-24"]'), titles(pg, '[data-sub="2026-12-24"]'))
    ck('topshirilgan soni: reels 5', 'Reels: 5' in txt(pg, '[data-sec=done] > summary'), txt(pg, '[data-sec=done] > summary'))
    ow = pg.evaluate("()=>document.documentElement.scrollWidth<=window.innerWidth+1")
    ck('telefonda gorizontal siljish yo‘q', ow)
    shot(pg, 'week')
    ck('JS xato yo‘q (videolar)', not errs, errs)
    ctx.close()
    # kechikkan video yo'q holat
    ctx, pg, errs = page(br, [x for x in ITEMS if x['id'] not in ('a1', 'a2')])
    ck('kechikkan yo‘q: qizil ogohlantirish va nuqta chiqmaydi', pg.locator('#mb-late-alert').count() == 0 and pg.evaluate("()=>document.getElementById('mb-late-dot').hidden===true"))
    ck('kechikkan yo‘q: «Kechikayotgan videolar» papkasi baribir ko‘rinadi', pg.locator('[data-sec=late]').count() == 1 and pg.locator('[data-sec=late]').is_visible())
    ck('kechikkan yo‘q: papka soni 0, «Kechikayotgan video yo‘q» yozuvi', txt(pg, '[data-sec=late] .cnt').strip() == '0' and 'Kechikayotgan video yo‘q' in txt(pg, '[data-sec=late]'), txt(pg, '[data-sec=late]'))
    ck('kechikkan yo‘q: papka qizil emas', not pg.evaluate("()=>document.querySelector('[data-sec=late]')?.classList.contains('red')"))
    shot(pg, 'week_nolate')
    ctx.close()
    ctx, pg, errs = page(br, folder=None)
    ck('server havola bermasa Drive tugmasi chiqmaydi', pg.locator('#mb-drive').count() == 0)
    ctx.close()
    ctx, pg, errs = page(br, folder='javascript:alert(1)')
    ck('Drive bo‘lmagan havola ko‘rsatilmaydi', pg.locator('#mb-drive').count() == 0 and pg.locator('a[href^="javascript"]').count() == 0)
    ck('JS xato yo‘q (kechikishsiz)', not errs, errs)
    ctx.close()


def run_salary(br):
    print('--- Oylik')
    ctx, pg, errs = page(br)
    pg.locator('.tabs [data-tab=salary]').click()
    pg.wait_for_timeout(300)
    pg.locator('#mb-month').select_option('2026-12')
    pg.wait_for_timeout(400)
    rows = pg.evaluate("()=>[...document.querySelectorAll('#mb-salary [data-row]')].map(r=>[r.dataset.row,r.querySelector('b').textContent.trim()])")
    keys = [r[0] for r in rows]
    ck('ustunlar tartibi: Tasdiqlangan oylik, Bonus, Jarima, Avans, Qoldi', keys == ['approved', 'reward', 'penalty', 'advance', 'left'], rows)
    lab = txt(pg, '#mb-salary')
    for w in ['Tasdiqlangan oylik', 'Bonus', 'Jarima', 'Avans', 'Qoldi']:
        ck('nomi bor: ' + w, w in lab, lab)
    d = dict(rows)
    ck('qiymatlar to‘g‘ri', d.get('approved') == '4 000 000 so‘m' and d.get('reward') == '+330 000 so‘m' and d.get('penalty') == '−50 000 so‘m' and d.get('advance') == '−800 000 so‘m' and d.get('left') == '3 480 000 so‘m', d)
    ck('bonus/jarima sabablari ko‘rinadi', 'Reels 100k ko‘rildi' in lab and 'Kechikish' in lab, lab)
    ck('avanslar ro‘yxati (2 ta)', pg.locator('#mb-salary [data-adv]').count() == 2)
    ck('oy holati', 'tasdiqlangan' in lab.lower(), lab)
    pg.locator('#mb-month').select_option('2026-11'); pg.wait_for_timeout(400)
    lab = txt(pg, '#mb-salary')
    ck('2027-yil yanvargacha tasdiqlanmagan oy: taxminiy hisob yo‘q, qoldi 0', 'Tasdiqlanmagan' in lab and 'yanvardan' in lab and 'taxminiy' not in lab.lower() and '4 000 000' not in lab and txt(pg, '#mb-salary [data-row=left] b').strip() == '0 so‘m', lab)
    pg.locator('#mb-month').select_option('2026-10'); pg.wait_for_timeout(400)
    lab = txt(pg, '#mb-salary')
    ck('yopilgan oy: oylik sifatida berilgan qatori + qoldi 0', 'Oylik sifatida berilgan' in lab and '0 so‘m' in txt(pg, '#mb-salary [data-row=left]'), lab)
    pg.locator('#mb-month').select_option('2026-09'); pg.wait_for_timeout(400)
    ck('yashirilgan oy xabari', 'yopgan' in txt(pg, '#mb-salary'), txt(pg, '#mb-salary'))
    pg.locator('#mb-month').select_option('2026-12'); pg.wait_for_timeout(400)
    ow = pg.evaluate("()=>document.documentElement.scrollWidth<=window.innerWidth+1")
    ck('oylik: gorizontal siljish yo‘q', ow)
    shot(pg, 'salary')
    ck('JS xato yo‘q (oylik)', not errs, errs)
    ctx.close()
    ctx, pg, errs = page(br, now=datetime(2027, 1, 15, 6, 0, tzinfo=timezone.utc))
    pg.locator('.tabs [data-tab=salary]').click(); pg.wait_for_timeout(300)
    pg.locator('#mb-month').select_option('2027-01'); pg.wait_for_timeout(400); lab = txt(pg, '#mb-salary')
    ck('2027-yil yanvar: FIX bo‘yicha taxminiy hisob ishlaydi', 'taxminiy' in lab.lower() and '4 000 000' in txt(pg, '#mb-salary [data-row=left]'), lab)
    ctx.close()


with sync_playwright() as p:
    exe = os.environ.get('PW_CHROMIUM') or ('/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    try:
        br = p.chromium.launch()
    except Exception:
        br = p.chromium.launch(executable_path=exe)
    try:
        run_week(br)
        run_salary(br)
    finally:
        br.close()
        srv.terminate()
print('\nNATIJA:', 'hammasi OK' if not fails else 'FAIL: ' + '; '.join(fails))
raise SystemExit(1 if fails else 0)
