"""Supporter paneli: telefon, planshet, kompyuter ko'rinishi (soxta Supabase). python3 tests/supporter/layout_test.py"""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PORT = int(os.environ.get('PORT', '8799'))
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
DS = {'groups': [G1, G2, G3, G4], 'people': P, 'events': [{'id': 'v1', 'type': 'group-module', 'group': 'A101', 'lessonDate': '2026-12-16', 'date': '2026-12-16', 'topic': 'Beginner · 3 a/b'}],
      'enrollments': [{'id': 'e1', 'personId': 'p1', 'group': 'A101', 'status': 'Faol', 'marks': {'2026-12-16': 'present', '2026-12-18': 'absent'}}, {'id': 'e2', 'personId': 'p2', 'group': 'A101', 'status': 'Faol', 'marks': {'2026-12-16': 'late'}},
                      {'id': 'e5', 'personId': 'p1', 'group': 'I101', 'status': 'Faol'}, {'id': 'e6', 'personId': 'p1', 'group': 'T101', 'status': 'Faol'}, {'id': 'e4', 'personId': 'p3', 'group': 'A101', 'status': 'Arxiv'}, {'id': 'e3', 'personId': 'p1', 'group': 'K101', 'status': 'Faol', 'marks': {'2026-12-16': 'present'}}]}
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
          'T101': {'p1': {'a': [A(2, 'Reading', 9, lv=1), A(2, 'Listening', 10, lv=0)], 'b': []}}}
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


def page(br, panel, role, sid, skey, store, ls, size):
    ctx = br.new_context(viewport=size, device_scale_factor=1)
    pg = ctx.new_page()
    pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.abort())
    prof = {'id': 'u1', 'full_name': 'X', 'phone': '+998910000021', 'role': role, 'branch_id': 'b', 'active': True, 'position': ''}
    js = "(()=>{const s=%s;try{if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}sessionStorage.setItem('%s','%s');sessionStorage.setItem('naGuardRl','1')}catch(e){}})();" % (json.dumps(ls), skey, sid)
    js += FAKE.replace('__STORE__', json.dumps(store)).replace('__PROF__', json.dumps(prof)).replace('__ACL__', json.dumps(ACL[role])).replace('__REG__', json.dumps(REG)).replace('__BOARD__', json.dumps(BOARD)).replace('__SCORES__', json.dumps(SCORES))
    pg.add_init_script(js)
    pg.clock.install(time='2026-12-21T10:00:00+05:00')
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

VIEWS = ('home', 'booking', 'tasks', 'works', 'roadmap', 'salary', 'rating')
try:
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for w, hh in ((360, 740), (390, 844), (820, 1180), (1000, 700), (1366, 768), (1920, 1000)):
            pg = page(br, 'supporter', 'supporter', 'S1', 'naSupporterSession', STORE, OLD, {'width': w, 'height': hh})
            pg.wait_for_selector('#sps-root .sps-lesson', timeout=15000); pg.wait_for_timeout(1300)
            n = pg.evaluate("(()=>{const r=document.querySelector('nav.mobile-nav').getBoundingClientRect(),m=document.querySelector('.app-main').getBoundingClientRect();return [r.left,r.top,r.width,r.bottom,m.left,m.width]})()")
            if w >= 1000: ck(f'{w}: menyu chapda, sahifa yonida', n[0] == 0 and n[1] == 0 and n[2] < 260 and n[4] >= n[2] and n[5] > w * .6, n)
            else: ck(f'{w}: menyu pastda', abs(n[3] - hh) < 2 and n[5] <= 760, n)
            bad = []
            for v in VIEWS:
                pg.click(f'nav [data-view={v}]'); pg.wait_for_timeout(250)
                if pg.evaluate('document.documentElement.scrollWidth>innerWidth'): bad.append(v + ' yonga chiqdi')
                if not pg.evaluate("v=>document.querySelector('nav .active').dataset.view===v&&document.querySelector('#sp-view').offsetHeight>80", v): bad.append(v)
                x = pg.evaluate("""()=>{const k=[...document.querySelector('#sp-view').children].filter(e=>e.offsetHeight).map(e=>[e.className,e.getBoundingClientRect()]);
                  for(let i=0;i<k.length;i++)for(let j=i+1;j<k.length;j++){const a=k[i][1],b=k[j][1];if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2)return k[i][0]+' × '+k[j][0]}return ''}""")
                if x: bad.append(v + ' ustma-ust: ' + x)
            ck(f'{w}: 7 bo‘lim ochiladi, yonga chiqmaydi, ustma-ust emas', not bad, bad)
            pg.click('#profile-button'); ck(f'{w}: profil menyusida «Chiqish»', pg.locator('#logout').is_visible())
            ck(f'{w}: JS xato yo‘q', not pg.errs, pg.errs); pg.context.close()
finally:
    srv.kill()
print('FAILS:', fails); raise SystemExit(bool(fails))
