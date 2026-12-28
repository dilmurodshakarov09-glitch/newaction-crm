"""Supporter: jadvaldan guruh ichini ko'rish (faqat o'qish) + rol chegarasidan keyingi sinxronlash (soxta Supabase).
Ishga tushirish: python3 tests/supporter/group_view_test.py
 - eski to'liq nusxa (lidlar, moliya, PIN) brauzerdan tozalanadi, server bergan qisqartirilgan nusxa qoladi;
 - guruh bosilganda «Reyting ballari» (o'qituvchidagi modul/skill jadvali), «Imtihonlar», «O'quvchilar» (telefon), «Davomat»; tahrirlash va moliya yo'q;
 - guruh tarkibi o'zgarsa, versiyasi o'zgarmagan bog'liq kalitlar ham qayta olinadi (supporter va o'qituvchi)."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PORT = int(os.environ.get('PORT', '8797'))
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', REPO], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
fails = []


def ck(n, c, e=''):
    print(('OK   ' if c else 'FAIL ') + n, ('' if c else str(e)[:500]))
    if not c:
        fails.append(n)


def st(i, name, role, ph):
    return {'id': i, 'name': name, 'role': role, 'position': role, 'phone': ph, 'branch': '26-mikrorayon', 'status': 'Faol', 'v': 1}


REG = {'list': [st('S1', 'Sup Bir', 'Supporter', '+998 91 000 00 21'), st('T1', 'Ustoz Bir', 'O‘qituvchi', '+998 91 000 00 22')]}
G1 = {'name': 'K101', 'branch': '26-mikrorayon', 'direction': 'Kids', 'course': 'Go Getter', 'book': 'Go Getter', 'klevel': 1, 'kmod': 1, 'teacher': 'Ustoz Bir', 'teacherId': 'T1', 'time': '09:00', 'duration': 90,
      'room': '1-xona', 'days': ['mon', 'wed', 'fri'], 'status': 'Faol', 'capacity': 12, 'startDate': '2026-12-01', 'endDate': '2027-06-30'}
G2 = {'name': 'A101', 'branch': '26-mikrorayon', 'direction': 'Ingliz tili', 'course': 'Beginner', 'teacher': 'Ustoz Bir', 'teacherId': 'T1', 'time': '11:00', 'duration': 90, 'room': '2-xona', 'days': ['mon', 'wed', 'fri'],
      'status': 'Faol', 'capacity': 12, 'startDate': '2026-12-01', 'endDate': '2027-06-30', 'module': '3-1', 'exams': [{'id': 'x1', 'name': 'Oraliq', 'date': '2026-12-18', 'pass': 60, 'max': 100, 'parts': {'Grammar': 50, 'Speaking': 50}},
      {'id': 'x2', 'name': 'Yakuniy', 'date': '2026-12-30', 'pass': 60, 'max': 100, 'parts': {'Grammar': 100}}]}
P = [{'id': 'p1', 'name': 'Aziz Karimov', 'phone': '+998 90 111 11 11', 'phone2': '+998 90 111 11 12'}, {'id': 'p2', 'name': '<img src=x onerror=window.XSS=1>', 'phone': '+998 90 222 22 22'},
     {'id': 'p3', 'name': 'Dilnoza', 'phone': '+998 90 333 33 33'}]
G3 = {**G2, 'name': 'I101', 'course': 'IELTS', 'time': '14:00', 'module': 'Essay', 'exams': []}
G4 = {**G2, 'name': 'T101', 'course': 'Multilevel Turbo', 'level': 'Elementary', 'time': '16:00', 'module': '2-1', 'exams': []}
G5 = {**G2, 'name': 'N101', 'course': 'Individual', 'level': 'Pre-Intermediate', 'time': '18:00', 'module': '2-modul', 'exams': []}
DS = {'groups': [G1, G2, G3, G4, G5], 'people': P, 'events': [{'id': 'v1', 'type': 'group-module', 'group': 'A101', 'lessonDate': '2026-12-16', 'date': '2026-12-16', 'topic': 'Beginner · 3 a/b'}],
      'enrollments': [{'id': 'e1', 'personId': 'p1', 'group': 'A101', 'status': 'Faol', 'marks': {'2026-12-16': 'present', '2026-12-18': 'absent'}}, {'id': 'e2', 'personId': 'p2', 'group': 'A101', 'status': 'Faol', 'marks': {'2026-12-16': 'late'}},
                      {'id': 'e5', 'personId': 'p1', 'group': 'I101', 'status': 'Faol'}, {'id': 'e6', 'personId': 'p1', 'group': 'T101', 'status': 'Faol'}, {'id': 'e7', 'personId': 'p1', 'group': 'N101', 'status': 'Faol'}, {'id': 'e4', 'personId': 'p3', 'group': 'A101', 'status': 'Arxiv'}, {'id': 'e3', 'personId': 'p1', 'group': 'K101', 'status': 'Faol', 'marks': {'2026-12-16': 'present'}}]}
FULL = json.loads(json.dumps(DS))
for x in FULL['people']:
    x['pin'] = '1234'
for x in FULL['enrollments']:
    x['balance'] = -500000
KIDS = {'daily': {'p1': {'2026-12-16': 30}}, 'grades': []}
OUT = {'finalExams': [{'examId': 'x1', 'exam': 'Oraliq', 'studentId': 'p1', 'group': 'A101', 'date': '2026-12-18', 'score': 72, 'max': 100, 'pass': 60, 'parts': {'Grammar': 40, 'Speaking': 32}},
                      {'examId': 'x1', 'exam': 'Oraliq', 'studentId': 'p2', 'group': 'A101', 'date': '2026-12-18', 'score': 41, 'max': 100, 'pass': 60, 'parts': {'Grammar': 21, 'Speaking': 20}}], 'examRating': [{'examId': 'x1', 'studentId': 'p1', 'group': 'A101', 'date': '2026-12-18', 'pts': 33}, {'id': 'L', 'lesson': True, 'examId': 'dars:2026-12-16', 'studentId': 'p1', 'group': 'I101', 'date': '2026-12-16', 'pts': 27}]}
A = lambda mod, sec, score, ws=None, lv=None: {'mod': mod, 'sec': sec, 'score': score, 'ws': ws, 'lv': lv}
SCORES = {'A101': {'p1': {'a': [A(3, 'Grammar 1', 4), A(3, 'Grammar 1', 3), A(3, 'Grammar 2', 5), A(3, 'Exercises 1', 9.5), A(3, 'Writing', 2, 7), A(2, 'Reading', 8)], 'b': ['0|3']}, 'p2': {'a': [], 'b': []}},
          'T101': {'p1': {'a': [A(2, 'Reading', 9, lv=1), A(2, 'Listening', 10, lv=0)], 'b': []}},
          'N101': {'p1': {'a': [A(2, 'Reading', 8, lv=2), A(2, 'Listening', 10, lv=0)], 'b': ['2|2']}}}
ACL = {'supporter': {'role': 'supporter', 'all': False, 'deny': ['newActionStaffRegistryV1'], 'rw': ['newActionSupporterV1', 'newActionAttendanceV2', 'newActionAttendanceDemo', 'newActionTasksV2', 'newActionSupBookingsV1'], 'ro': [], 'prefix_ro': ['newActionDemo']},
       'teacher': {'role': 'teacher', 'all': False, 'deny': [], 'rw': ['newActionDirectorSharedV1', 'newActionKidsV1', 'newActionStudentOutcomesV1', 'newActionAttendanceV2'], 'ro': [], 'prefix_ro': ['newActionDemo']}}
BOARD = [{'name': 'Aziz Karimov', 'group': 'A101', 'branch': '26-mikrorayon', 'pts': 47.5, 'me': False}, {'name': 'Aziz Karimov', 'group': 'K101', 'branch': '26-mikrorayon', 'pts': 30, 'me': False}]
FAKE = r"""
(()=>{const fx=window.__fx={store:__STORE__,puts:[],rpcs:[]};const keep=sessionStorage.getItem('__fxStore');if(keep)fx.store=JSON.parse(keep);
 const ok=d=>Promise.resolve({data:JSON.parse(JSON.stringify(d===undefined?null:d)),error:null});
 const chain=t=>{let f=null,one=false;const run=()=>{if(t==='profiles')return ok(one?__PROF__:[__PROF__]);if(t!=='app_state')return ok(one?null:[]);const r=Object.entries(fx.store).filter(([k])=>!f||f.includes(k)).map(([key,v])=>({key,data:v.d,version:v.v}));return ok(one?r[0]||null:r)};
  const o={select:()=>o,eq:(c,v)=>{if(c==='key')f=[v];return o},in:(c,v)=>{f=v;return o},order:()=>o,limit:()=>o,maybeSingle:()=>{one=true;return run()},single:()=>{one=true;return run()},then:(a,b)=>run().then(a,b)};return o};
 const client={auth:{getSession:()=>ok({session:{user:{id:'u1'},access_token:'t'}}),getUser:()=>ok({user:{id:'u1'}}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},from:chain,
  rpc:(n,a)=>{fx.rpcs.push([n,a]);if(n==='state_acl')return ok(__ACL__);if(n==='staff_directory')return ok(__REG__);if(n==='rating_board')return ok(__BOARD__);if(n==='rating_stamp')return ok('1');if(n==='sup_group_scores')return fx.fail?Promise.resolve({data:null,error:{message:'x'}}):ok(__SCORES__[a.p_group]);
   if(n==='state_put'){fx.puts.push(a);const c=fx.store[a.p_key];if((c?c.v:0)!==a.p_version)return Promise.resolve({data:null,error:{message:'conflict'}});fx.store[a.p_key]={d:a.p_data,v:(c?c.v:0)+1};return ok(fx.store[a.p_key].v)}return ok(null)},
  functions:{invoke:()=>ok(null)},channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}};
 window.supabase={createClient:()=>client}})();
"""


def page(br, panel, role, sid, skey, store, ls, size, now='2026-12-21T10:00:00+05:00', scores=None):
    ctx = br.new_context(viewport=size, device_scale_factor=1)
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    prof = {'id': 'u1', 'full_name': 'X', 'phone': '+998910000021', 'role': role, 'branch_id': 'b', 'active': True, 'position': ''}
    js = "(()=>{const s=%s;try{if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}sessionStorage.setItem('%s','%s');sessionStorage.setItem('naGuardRl','1')}catch(e){}})();" % (json.dumps(ls), skey, sid)
    js += FAKE.replace('__STORE__', json.dumps(store)).replace('__PROF__', json.dumps(prof)).replace('__ACL__', json.dumps(ACL[role])).replace('__REG__', json.dumps(REG)).replace('__BOARD__', json.dumps(BOARD)).replace('__SCORES__', json.dumps(scores or SCORES))
    pg.add_init_script(js)
    pg.clock.install(time=now)
    pg.goto(f'http://127.0.0.1:{PORT}/{panel}.html')
    return pg


def V(d, v=5):
    return {'d': d, 'v': v}


STORE = {'newActionDirectorSharedV1': V(DS), 'newActionKidsV1': V(KIDS), 'newActionStudentOutcomesV1': V(OUT), 'newActionDemoOffV1': V({'__raw': '1'}), 'newActionAttendanceV2': V({'records': {}, 'schedules': {}}),
         'newActionDirectorSettingsDemoV1': V({'rooms': [{'name': '1-xona', 'branch': '26-mikrorayon'}, {'name': '2-xona', 'branch': '26-mikrorayon'}], 'holidays': []}),
         'newActionStaffRatingPubV1': V({'v': 1, 'cur': '2026-12', 'at': '2026-12-21T04:00:00Z', 'months': {'2026-12': {'rows': {'S1': {'name': 'Sup Bir', 'role': 'Supporter', 'branch': '26-mikrorayon', 'parts': [30, 28, 25, 10], 'base': 93, 'cert': 2, 'crit': [['a', 30], ['b', 30], ['c', 30], ['d', 10]], 'ev': []}}}}})}
OLD = {'newActionDemoOffV1': '1', 'newActionSyncReadyV1': 'u1', 'newActionSyncVerV2': {k: v['v'] for k, v in STORE.items()}, 'newActionSyncRecoverV1': '1', 'newActionStaffRegistryV1': REG,
       'newActionDirectorSharedV1': FULL, 'newActionKidsV1': KIDS, 'newActionStudentOutcomesV1': OUT, 'newActionCloudAuthV1': {'access_token': 't', 'user': {'id': 'u1'}},
       'newActionDirectorLeadsDemoV1': {'leads': [{'id': 1, 'phone': '+998 99 999 99 99'}]}, 'newActionFinanceMockV1': {'payments': [{'id': 1, 'amount': 999}]}, 'newActionStudentLedgerV1': {'by': {'p1': 1}}}
LSJ = "k=>JSON.parse(localStorage.getItem(k)||'null')"
SHOT = os.environ.get('SHOTS')
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        # 10 ballik tizim (yanvar 2027): RPC first/month/at bergach dars bali chiqadi
        J = lambda sec, v, mx=5, mon='2027-01': {'mod': 3, 'sec': sec, 'score': v, 'ws': None, 'max': mx, 'first': True, 'month': mon, 'at': mon + '-04T10:00:00Z', 'group': 'A101'}
        pg = page(br, 'supporter', 'supporter', 'S1', 'naSupporterSession', STORE, OLD, {'width': 390, 'height': 844}, '2027-01-15T10:00:00+05:00',
                  {'A101': {'p1': {'a': [J('Grammar 1', 5), J('Exercises 1', 10, 10), J('Reading 1', 5), J('Writing 1', 5), J('Listening 1', 5)], 'b': []}, 'p2': {'a': [], 'b': []}}})
        pg.wait_for_selector('#sps-root .sps-lesson', timeout=15000); pg.wait_for_timeout(1200); pg.click('.sps-lesson:has-text("A101")'); pg.wait_for_selector('.spg-pt')
        r = pg.locator('#spg-body tr', has_text='Aziz').last.locator('.spg-pt').inner_text()
        ck('yanvar: 30/35 → 9 ball', r == '9' and '10 ballikda' in pg.inner_text('#spg-body') and not pg.errs, [r, pg.inner_text('#spg-body'), pg.errs]); pg.context.close()
        for size in ({'width': 390, 'height': 844}, {'width': 1366, 'height': 900}):
            tag = 'telefon' if size['width'] < 800 else 'kompyuter'
            pg = page(br, 'supporter', 'supporter', 'S1', 'naSupporterSession', STORE, OLD, size)
            pg.wait_for_selector('#sps-root .sps-lesson', timeout=15000)
            pg.wait_for_timeout(1200)
            pg.wait_for_selector('#sps-root .sps-lesson', timeout=15000)
            if tag == 'telefon':
                d = pg.evaluate(LSJ, 'newActionDirectorSharedV1')
                ck('eski PIN va balans brauzerdan tozalandi', all('pin' not in x for x in d['people']) and all('balance' not in e for e in d['enrollments']), d['people'][:1])
                ck('eski lidlar, moliya, balans nusxasi brauzerdan o‘chdi', all(pg.evaluate(LSJ, k) is None for k in ['newActionDirectorLeadsDemoV1', 'newActionFinanceMockV1', 'newActionStudentLedgerV1']))
            pg.click('.sps-lesson:has-text("A101")')
            pg.wait_for_selector('dialog.spg-dlg')
            pg.wait_for_selector('[data-spgt=mod]'); pg.click('[data-spgt=mod]'); pg.wait_for_selector('[data-spgmod]'); pg.wait_for_selector('.spg-c')
            ck(f'{tag}: 5 bo‘lim', pg.locator('[data-spgt]').all_inner_texts() == ['Ball', 'Modul bali', 'Imtihonlar', 'O‘quvchilar', 'Davomat'], pg.locator('[data-spgt]').all_inner_texts())
            row = lambda: pg.locator('#spg-body tr:has(.spg-c)', has_text='Aziz').locator('td').all_inner_texts()[1:]
            ck(f'{tag}: joriy modul ballari = o‘qituvchi qoidasi (qismlar yig‘indisi, ustoz bahosi, bonus)', row() == ['9/10', '11.5/20', '0/10', '0/10', '0/10', '7/10', '27.5/70'], row())
            seen = pg.inner_text('#spg-body'); pg.click('[data-spgt=pt]'); t = pg.inner_text('dialog.spg-dlg'); seen += t
            ck(f'{tag}: imtihon kuni reyting bali', '33' in t and '72/100' in t and 'Oraliq' in t, t)
            if SHOT:
                pg.screenshot(path=f'{SHOT}/spg-{tag}-pt.png')
            pg.select_option('[data-spgex]', 'x2')
            ck(f'{tag}: boshqa imtihon tanlanadi', pg.input_value('[data-spgex]') == 'x2')
            pg.click('[data-spgt=mod]'); pg.select_option('[data-spgmod]', '2')
            ck(f'{tag}: boshqa modul tanlanadi', row() == ['0/10', '0/20', '0/10', '0/10', '8/10', '0/10', '8/70'], row())
            pg.evaluate("()=>{__fx.fail=1}"); pg.clock.fast_forward(31000); pg.wait_for_timeout(200)
            ck(f'{tag}: aloqa uzilsa oxirgi ballar qoladi', 'Aloqa yo‘q' in pg.inner_text('#spg-body') and row()[4] == '8/10')
            pg.evaluate("()=>{__fx.fail=0}")
            pg.click('[data-spgt=ex]')
            t = pg.inner_text('#spg-body'); seen += t
            ck(f'{tag}: imtihon natijalari skillar bilan', 'Oraliq' in t and '72' in t and 'O‘tdi' in t and 'O‘tmadi' in t and '40' in t and 'hali o‘tkazilmagan' in t, t)
            if SHOT:
                pg.screenshot(path=f'{SHOT}/spg-{tag}-ex.png')
            pg.click('[data-spgt=st]')
            t = pg.inner_text('#spg-body'); seen += t
            ck(f'{tag}: o‘quvchilar va telefonlar (arxivdagi yo‘q)', 'Aziz Karimov' in t and '+998 90 111 11 11' in t and '+998 90 111 11 12' in t and '+998 90 222 22 22' in t and 'Dilnoza' not in t, t)
            ck(f'{tag}: telefon — qo‘ng‘iroq havolasi', pg.get_attribute('.spg-tel >> nth=0', 'href').startswith('tel:+99890'))
            if SHOT:
                pg.screenshot(path=f'{SHOT}/spg-{tag}-st.png')
            pg.click('[data-spgt=att]')
            t = pg.inner_text('#spg-body'); seen += t
            ck(f'{tag}: davomat va dars mavzusi', [pg.locator('.spg-m.' + k).count() for k in ('present', 'absent', 'late')] == [1, 1, 1] and 'Beginner · 3 a/b' in t, t)
            ck(f'{tag}: «Yo‘q» qizil', pg.eval_on_selector('.spg-m.absent', 'e=>getComputedStyle(e).backgroundColor') == 'rgb(220, 38, 69)')
            ck(f'{tag}: moliya so‘zlari yo‘q', not any(w in seen.lower() for w in ['balans', 'so‘m', 'qarz', 'narx', '500']), seen)
            ck(f'{tag}: tahrirlash yo‘q (input/select/textarea/saqlash)', pg.locator('dialog.spg-dlg :is(input,textarea,form)').count() == 0 and 'Saqlash' not in seen)
            ck(f'{tag}: XSS yo‘q', pg.evaluate('()=>window.XSS') is None)
            ov = pg.evaluate("()=>{const d=document.querySelector('dialog.spg-dlg').getBoundingClientRect(),b=document.querySelector('.spg-db');return [d.left>=0&&d.right<=innerWidth+1,b.scrollWidth<=b.clientWidth+1]}")
            ck(f'{tag}: oyna ekrandan chiqmaydi', ov == [True, True], ov)
            pg.click('dialog.spg-dlg [data-x]'); pg.wait_for_timeout(150)
            ck(f'{tag}: oyna yopiladi', pg.locator('dialog').count() == 0)
            pg.click('.sps-lesson:has-text("K101")'); pg.wait_for_timeout(200)
            t = pg.inner_text('#spg-body')
            ck(f'{tag}: Kids — kunlik ballar, imtihon bo‘limi yo‘q', '16 dek' in t.lower() and '30' in t and pg.locator('[data-spgt]').count() == 3, t)
            pg.click('[data-spgm="-1"]'); ck(f'{tag}: oldingi oy', 'noyabr, 2026' in pg.inner_text('#spg-body'))
            pg.click('dialog.spg-dlg [data-x]')
            pg.click('.sps-lesson:has-text("I101")'); pg.wait_for_timeout(200); t = pg.inner_text('#spg-body')
            ck(f'{tag}: IELTS — har dars bali', '27' in t and '16 dek' in t.lower() and pg.locator('[data-spgmod]').count() == 0, t)
            pg.click('dialog.spg-dlg [data-x]')
            pg.click('.sps-lesson:has-text("T101")'); pg.click('[data-spgt=mod]'); pg.wait_for_selector('.spg-c')
            ck(f'{tag}: Turbo — faqat shu daraja ballari', row() == ['0/10', '0/20', '0/10', '0/10', '9/10', '0/10', '9/70'], row())
            pg.click('dialog.spg-dlg [data-x]')
            pg.click('.sps-lesson:has-text("N101")'); pg.click('[data-spgt=mod]'); pg.wait_for_selector('.spg-c')
            ck(f'{tag}: Individual — faqat ustoz tanlagan daraja ballari', row() == ['0/10', '0/20', '0/10', '0/10', '8/10', '0/10', '8/70'] and 'Daraja: Pre-Intermediate' in pg.inner_text('#spg-body'), [row(), pg.inner_text('#spg-body')[-200:]])
            pg.click('dialog.spg-dlg [data-x]')
            if tag == 'telefon':
                # yangi o'quvchi qo'shildi: Kids versiyasi o'zgarmagan, lekin uning ballari kelishi kerak
                pg.evaluate("""()=>{const s=window.__fx.store,d=s.newActionDirectorSharedV1;d.d.people.push({id:'p9',name:'Yangi',phone:'+998 90 999 99 99'});d.d.enrollments.push({id:'e9',personId:'p9',group:'K101',status:'Faol',marks:{}});d.v++;s.newActionKidsV1.d.daily.p9={'2026-12-02':21}}""")
                pg.clock.fast_forward(16000); pg.wait_for_timeout(400); pg.clock.fast_forward(1000); pg.wait_for_timeout(400)
                ck('guruh tarkibi o‘zgardi: yangi o‘quvchi ballari o‘zi keldi', (pg.evaluate(LSJ, 'newActionKidsV1')['daily'].get('p9') or {}).get('2026-12-02') == 21, pg.evaluate(LSJ, 'newActionKidsV1'))
                pg.click('[data-view=rating] >> visible=true')
                ck('xodimlar reytingi: tayyor nusxadan', '95' in pg.inner_text('#nr-root') and 'Sup Bir' in pg.inner_text('#nr-root'), pg.inner_text('#nr-root')[:300])
            ck(f'{tag}: ruxsatsiz kalit yozilmaydi', not [p for p in pg.evaluate('()=>window.__fx.puts') if p['p_key'] not in ACL['supporter']['rw']], pg.evaluate('()=>window.__fx.puts.map(p=>p.p_key)'))
            ck(f'{tag}: JS xato yo‘q', not pg.errs, pg.errs)
            pg.context.close()
        # o'qituvchi: eski to'liq nusxa tozalanadi, yangi o'quvchi ballari keladi va ustidan yozilmaydi
        tls = {**OLD, 'newActionKidsV1': {'daily': {'p1': {'2026-12-16': 30}, 'pX': {'2026-12-01': 9}}, 'grades': []}}
        pg = page(br, 'teacher', 'teacher', 'T1', 'naTeacherSession', STORE, tls, {'width': 390, 'height': 844})
        pg.wait_for_timeout(3000)
        d = pg.evaluate(LSJ, 'newActionDirectorSharedV1'); k = pg.evaluate(LSJ, 'newActionKidsV1')
        ck('o‘qituvchi: eski PIN/balans va begona o‘quvchi ballari tozalandi', all('pin' not in x for x in d['people']) and 'pX' not in k['daily'], (d['people'][:1], k))
        ck('o‘qituvchi: begona kalitlar o‘chdi', pg.evaluate(LSJ, 'newActionDirectorLeadsDemoV1') is None)
        pg.evaluate("""()=>{const s=window.__fx.store,d=s.newActionDirectorSharedV1;d.d.people.push({id:'p9',name:'Yangi',phone:'+998 90 999 99 99'});d.d.enrollments.push({id:'e9',personId:'p9',group:'K101',status:'Faol',marks:{}});d.v++;s.newActionKidsV1.d.daily.p9={'2026-12-02':21}}""")
        pg.clock.fast_forward(16000); pg.wait_for_timeout(400); pg.clock.fast_forward(1000); pg.wait_for_timeout(400)
        ck('o‘qituvchi: yangi o‘quvchining oldingi ballari o‘zi keldi', (pg.evaluate(LSJ, 'newActionKidsV1')['daily'].get('p9') or {}).get('2026-12-02') == 21)
        ck('o‘qituvchi: guruhi ko‘rinadi', 'K101' in pg.content())
        ck('o‘qituvchi: JS xato yo‘q', not pg.errs, pg.errs)
        br.close()
finally:
    srv.terminate()
print('FAILS:', fails)
raise SystemExit(1 if fails else 0)
