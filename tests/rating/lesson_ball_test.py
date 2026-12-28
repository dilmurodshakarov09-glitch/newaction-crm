"""10 ballik «Ball»: brauzer (lesson-ball.js) va baza (rating_rows) hisobi bir xilmi — tasodifiy ma'lumotda; jadval chegaralari; dekabr o'zgarmasligi.
Vaqtinchalik lokal Postgres.  python3 tests/rating/lesson_ball_test.py   (SEED=…)"""
import glob, json, os, random, subprocess, sys, tempfile, shutil
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PG = sorted(glob.glob('/usr/lib/postgresql/*/bin'))[-1]
T = tempfile.mkdtemp(prefix='na-ball-', dir='/tmp'); os.chmod(T, 0o755); shutil.chown(T, 'postgres') if os.getuid() == 0 else None
run = lambda c: subprocess.run(['su', 'postgres', '-c', c] if os.getuid() == 0 else ['bash', '-c', c], check=True, stdout=subprocess.DEVNULL)
run(f'{PG}/initdb -D {T}/d -A trust -U postgres'); run(f"{PG}/pg_ctl -D {T}/d -o '-p 55449 -k {T} -c listen_addresses=' -l {T}/l start")
fails = []
def ck(n, c, e=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(e)[:900]); c or fails.append(n)
def sql(q):
    p = subprocess.run(['psql', '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-h', T, '-p', '55449', '-U', 'postgres'], input=q, text=True, capture_output=True)
    if p.returncode: raise SystemExit(p.stderr)
    return p.stdout.strip()
random.seed(int(os.environ.get('SEED', '7')))
SK = ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing']
CR = {'BG': 'Beginner 299,000', 'EL': 'Elementary', 'PI': 'Pre-Intermediate', 'IN': 'Intermediate', 'TB': 'Multilevel Turbo', 'ID': 'Individual', 'IE': 'IELTS'}
groups = [{'name': k, 'course': v, 'direction': 'Ingliz tili', 'status': 'Faol', **({'level': 'Elementary'} if k in ('TB', 'ID') else {})} for k, v in CR.items()] + [{'name': 'KD', 'course': 'Go Getter', 'direction': 'Kids', 'status': 'Faol'}]
people = [{'id': f'p{i}', 'name': f'O{i}'} for i in range(12)]; enr = [{'personId': p['id'], 'group': g['name'], 'status': 'Faol'} for p in people for g in groups]
works, u, er, daily = [], {}, [], {}
MO = ['2026-12', '2027-01', '2027-02']
for p in people:
    A = []
    for g in CR:
        for m in random.sample(range(1, 13), 5):
            for s in SK:
                for part in (1, 2):
                    if random.random() < .35: continue
                    sec = s if s == 'Grammar' and random.random() < .3 else f'{s} {part}'; mx = 10 if s == 'Exercises' else random.choice([5, 5, 5, 10])
                    mo = random.choice(MO); a = {'group': g, 'mod': m, 'sec': sec, 'max': mx, 'score': random.randint(0, mx * 2) / 2, 'first': random.random() < .85, 'month': mo, 'at': f'{mo}-{random.randint(1,28):02d}T10:00:00Z'}
                    if g in ('TB', 'ID'): a['lv'] = random.randint(0, 3)
                    if random.random() < .1: a['workId'] = f'w{len(works)}'; works.append({'id': a['workId'], 'score': random.choice([0, 3, 4.5, 12, None])})
                    A.append(a)
        for d in ('2026-12-05', '2027-01-08', '2027-02-09'):
            if random.random() < .5: er.append({'studentId': p['id'], 'group': g, 'date': d, 'pts': random.choice([3, 9, 10, 28, 35])})
    u[p['id']] = {'attempts': A}; daily[p['id']] = {d: random.choice([4, 10, 33, '7']) for d in ('2026-12-05', '2027-01-08', '2027-01-10') if random.random() < .8}
st = {'newActionDirectorSharedV1': {'groups': groups, 'people': people, 'enrollments': enr}, 'newActionStudentAppV1': {'u': u}, 'newActionStudentWorksV1': {'items': works},
      'newActionStudentOutcomesV1': {'examRating': er}, 'newActionKidsV1': {'daily': daily}}
rows = lambda m: {tuple(x.split('|')[:2]): float(x.split('|')[2]) for x in sql(f"select pid||'|'||grp||'|'||pts from app_private.rating_rows('{m}')").split('\n')}
try:
    sql("create role authenticated; create role anon; create schema app_private; create table app_private.app_state_store(key text primary key,data jsonb);" +
        ''.join(f"insert into app_private.app_state_store values('{k}',$J${json.dumps(v)}$J$);" for k, v in st.items()))
    full = open(R + '/tools/sql/2026-12-lesson-ball.sql', encoding='utf8').read(); sql(open(R + '/tools/sql/2026-12-exam-rating.sql', encoding='utf8').read()); dec0 = rows('2026-12'); jan0 = rows('2027-01')
    sql(full[:full.index('\n-- Supporter')]); ck('dekabr hisobi o‘zgarmadi', rows('2026-12') == dec0); ck('yanvar yangi tizimda', rows('2027-01') != jan0)
    js = """const fs=require('fs');global.window={};eval(fs.readFileSync(process.argv[1],'utf8'));const B=window.NABall,S=JSON.parse(fs.readFileSync(0,'utf8')),W={};S.newActionStudentWorksV1.items.forEach(w=>{if(w.score!=null)W[w.id]=w.score});
 const out={conv:[0,.5,1,7,7.5,8,11.5,12,14.5,15,17,18,20,21,23,24,26,27,29.5,30,32.5,33,35].map(x=>B.conv(x)),keys:[B.key('3 a/b',{course:'Elementary'}),B.key('2 b',{course:'Intermediate'}),B.key('Elementary · 4 c/d',{course:'Multilevel Turbo'}),B.key('Essay',{course:'IELTS'})]};
 for(const m of ['2027-01','2027-02'])for(const e of S.newActionDirectorSharedV1.enrollments){const g=S.newActionDirectorSharedV1.groups.find(x=>x.name===e.group),A=S.newActionStudentAppV1.u[e.personId].attempts,sc=a=>a.workId&&W[a.workId]!==undefined?W[a.workId]:a.score;
  const v=g.direction==='Kids'?Object.entries(S.newActionKidsV1.daily[e.personId]).filter(x=>x[0].startsWith(m)).reduce((t,x)=>t+B.cap(x[1],x[0]),0):B.total(A,sc,g,m)+S.newActionStudentOutcomesV1.examRating.filter(x=>x.studentId===e.personId&&x.group===g.name&&x.date.startsWith(m)).reduce((t,x)=>t+B.cap(x.pts,x.date),0)*B.rf(g);out[m+'|'+e.personId+'|'+g.name]=v;
  if(g.direction!=='Kids'){const d=B.days(A,sc,g,m,{[m+'-05']:'3 a/b'}),t=Object.values(d).reduce((a,x)=>a+x.b,0);if(Math.abs(t-B.total(A,sc,g,m))>1e-6)out.bad=(out.bad||0)+1}}
 console.log(JSON.stringify(out))"""
    o = json.loads(subprocess.run(['node', '-e', js, R + '/lesson-ball.js'], input=json.dumps(st), text=True, capture_output=True, check=True).stdout)
    ck('jadval chegaralari', o['conv'] == [0, 0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10], o['conv'])
    ck('mavzudan qism', o['keys'] == ['1|3|1', '9|2|2', '1|4|2', ''], o['keys']); ck('kunlar yig‘indisi = oy jami', 'bad' not in o, o.get('bad'))
    for m in ('2027-01', '2027-02'):
        r = rows(m); d = {k: (v, o[f'{m}|{k[0]}|{k[1]}']) for k, v in r.items() if abs(v - o[f'{m}|{k[0]}|{k[1]}']) > 1e-6}
        ck(f'{m}: baza = brauzer ({len(r)} qator, noldan farqli {sum(1 for v in r.values() if v)})', not d, list(d.items())[:6])
    sql("select 1; drop function if exists x();"); rb = open(R + '/tools/sql/2026-12-lesson-ball.rollback.sql', encoding='utf8').read(); i = rb.index('CREATE OR REPLACE FUNCTION public.sup_group'); sql(rb[:i]); ck('rollback', rows('2027-01') == jan0)
finally:
    run(f'{PG}/pg_ctl -D {T}/d stop -m immediate'); shutil.rmtree(T, ignore_errors=True)
print('FAILS:', fails); sys.exit(1 if fails else 0)
