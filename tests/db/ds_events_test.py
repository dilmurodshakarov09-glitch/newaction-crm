#!/usr/bin/env python3
"""tools/sql/2026-12-ds-events.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot.
Hodisalar alohida jadvalga ko'chgach ham har rol AYNAN avvalgidek ko'radi/yozadi: bir nechta «brauzer» (direktor, menejer, o'qituvchi, supporter)
tasodifiy o'zgarishlarni ds_pull/ds_put bilan almashadi va har qadamda eski yo'l (state_view/state_merge) natijasi bilan solishtiriladi.
Ishga tushirish: python3 tests/db/ds_events_test.py"""
import json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55467'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
DS = 'newActionDirectorSharedV1'
psql(f=MG); psql(f=os.path.join(H, 'save_load_prod.sql'))
psql("create function public.student_state() returns jsonb language sql as 'select null::jsonb'; create function public.student_state_since(p_known jsonb) returns jsonb language sql as 'select null::jsonb'")
psql(f=os.path.join(SQ, '2026-12-save-load.sql'))
psql("""create table if not exists app_private.daily_backups(id bigint generated always as identity, taken_at timestamptz default now(), kind text, key text, data jsonb, version bigint)""")
for t in ['students', 'enrollments', 'payments', 'attendance', 'manual_grades', 'daily_points', 'leads', 'expenses', 'study_groups', 'rooms', 'holidays']: psql(f'create table if not exists public.{t}(id int)')
rt = open(os.path.join(SQ, '2026-12-daily-backups-retention.sql'), encoding='utf8').read(); i = rt.lower().index('create or replace function app_private.take_daily_backup'); psql(rt[i:rt.index('$function$', rt.index('$function$', i) + 5) + 10])
MIG = os.path.join(SQ, '2026-12-ds-events.sql'); BACK = os.path.join(SQ, '2026-12-ds-events.rollback.sql')
FNS = ['state_put', 'student_put', 'student_state_k', 'take_daily_backup']
md = lambda: psql("select string_agg(proname||'='||md5(prosrc),',' order by proname) from pg_proc where proname in('" + "','".join(FNS) + "')")
OLD = md(); VW = psql("select pg_get_viewdef('public.app_state'::regclass)||coalesce(array_to_string((select reloptions from pg_class where oid='public.app_state'::regclass),','),'')")
# o'quvchi (student_put / student_state) — eski kod natijasi
S = '88888888-8888-8888-8888-888888888888'; U['stu'] = S
psql(f"insert into public.profiles(id,role,full_name,phone) values('{S}','student','Aziz','+998 91 111 22 33')")
D[DS]['people'][0]['phone'] = '+998911112233'
D[DS]['events'] = [{'id': 'v1', 'type': 'attendance', 'group': 'G1', 'date': '2026-12-01', 'at': '2026-12-01T10:00:00.111Z'}, {'id': 'v2', 'type': 'payment', 'group': 'G1', 'personId': 'p1', 'amount': 1}, {'id': 'v3', 'type': 'attendance', 'group': 'G2'},
  {'id': 'v4', 'type': 'person-edit', 'personId': 'p2'}, {'id': 'v5', 'type': 'group-module', 'group': 'G1', 'topic': '1 a/b'}, {'id': 'v6', 'type': 'note', 'branch': '21-mikrorayon'}, {'id': 'v7', 'type': 'groupmsg', 'group': 'G1', 'personId': 'p1', 'actor': 'Aziz', 'text': 'salom'}, {'id': 'v8', 'type': 'note', 'personId': ''}]
psql("grant usage on schema public to authenticated")
sj = lambda e: json.loads(psql(sess('stu') + 'select ' + e))
fulld = lambda: json.loads(psql(f"select data::text from public.app_state where key='{DS}'"))
q = lambda o: "$j$" + json.dumps(o, ensure_ascii=False) + "$j$::jsonb"
stp = {**D[DS], 'events': [e for e in D[DS]['events'] if e['id'] != 'v7'] + [{'id': 's1', 'type': 'groupmsg', 'group': 'G1', 'personId': 'p1', 'actor': 'Aziz', 'text': 'yangi'}, {'id': 's2', 'type': 'groupmsg', 'group': 'G2', 'actor': 'Aziz'}]}


def student():
    reset(); a = sj('public.student_state()'); psql(sess('stu') + f"select public.student_put('{DS}',{q(stp)})"); b = fulld(); return a, b, sj('public.student_state()')


reset(); oldstu = student(); reset(); before = fulld(); views = {w: get(w, DS) for w in ('dir', 'mgr', 'teacher', 'sup')}
v0 = int(psql(f"select version from app_private.app_state_store where key='{DS}'"))
print('— MIGRATSIYA —')
psql(f=MIG)
ok('ma’lumot va versiya o‘zgarmadi', fulld() == before and int(psql(f"select version from app_private.app_state_store where key='{DS}'")) == v0)
ok('qatorda hodisalar yo‘q, hammasi jadvalda', psql(f"select data ? 'events' from app_private.app_state_store where key='{DS}'") == 'f' and psql('select count(*) from app_private.ds_events') == str(len(before['events'])))
ok('har rol avvalgidek ko‘radi (eski sahifalar)', all(get(w, DS) == views[w] for w in views))
ok('ko‘rinish himoyasi (security_barrier) saqlangan', 'security_barrier=true' in psql("select array_to_string(reloptions,',') from pg_class where oid='public.app_state'::regclass"))
rc, o, e = psql(sess('dir') + 'select * from app_private.ds_events', check=False); ok('jadval brauzerdan yopiq', rc != 0 and 'permission denied' in e, e)
rc, o, e = psql("set role anon; select public.ds_pull(0)", check=False); ok('kirmagan odam ds_pull chaqira olmaydi', rc != 0, o)
a = get('nobr', DS); r = json.loads(psql(sess('nobr') + 'select public.ds_pull(0)') or 'null'); ok('filialsiz xodim: eski yo‘l bilan bir xil', (r and {**r['core'], 'events': r['events']}) == a, (a and [len(a[k]) for k in ('groups', 'people', 'events')], r and len(r['events'])))
for w in ('mk', 'stu'):
    a = psql(sess(w) + 'select public.ds_pull(0) is null', check=False); b = psql(sess(w) + "select public.ds_put(1,null,'[{\"id\":\"zz\"}]')", check=False); ok(f'{w}: o‘qiy ham, yoza ham olmaydi', (a[0] != 0 or a[1] == 't') and b[0] != 0, (a, b))
r = psql(sess('sup') + "select public.ds_put(1,null,'[{\"id\":\"zz\",\"group\":\"G1\"}]')", check=False); ok('supporter yoza olmaydi', r[0] != 0 and 'Ruxsat' in r[2], r)
newstu = student(); strip = lambda t: [{**x, 'keys': {k: v for k, v in x['keys'].items()}} if 'keys' in x else x for x in t]
ok('o‘quvchi holati va guruh xabari yuborishi avvalgidek', strip(oldstu) == strip(newstu), (oldstu[1]['events'], newstu[1]['events']))

print('— TASODIFIY ALMASHUV —')
psql("""create function public.tmerge(db jsonb, cl jsonb) returns jsonb language sql security definer as $$ select app_private.state_merge('newActionDirectorSharedV1',db,cl) $$""")
rnd = random.Random(int(os.environ.get('SEED', '5'))); BR = ['26-mikrorayon', '21-mikrorayon', '21-Mikrorayon ']; gid = [0]
maybe = lambda p, d: d if rnd.random() < p else {}
nid = lambda p: (gid.__setitem__(0, gid[0] + 1), f'{p}{gid[0]}')[1]
at = lambda: f'2026-12-{rnd.randint(1, 28):02d}T{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:{rnd.randint(0, 59):02d}.{rnd.randint(0, 999):03d}Z'
TE = [('Ali Teacher', 'aaaaaaaa'), ('Vali Teacher', 'bbbbbbbb')]


def ev(gs, ps, es): return {'id': nid('v'), 'type': rnd.choice(['attendance', 'group-module', 'payment', 'person-edit', 'note']), **maybe(.9, {'at': at()}), **maybe(.6, {'group': rnd.choice(gs + ['Yoq', ''])}), **maybe(.3, {'branch': rnd.choice(BR + ['Nomalum', ''])}), **maybe(.5, {'personId': rnd.choice(ps + ['', 'px'])}), **maybe(.2, {'enrollmentId': rnd.choice(es)}), 'n': rnd.randint(1, 9)}
def grp(): t = rnd.choice(TE); return {'name': nid('G'), 'branch': rnd.choice(BR), 'teacher': t[0], **maybe(.5, {'teacherId': t[1]}), 'price': 5, 'exams': []}


def mkds():
    G = [grp() for _ in range(rnd.randint(2, 7))]; gs = [g['name'] for g in G]; P = [{'id': nid('p'), 'name': 'N', 'pin': '1234', 'phone': '1'} for _ in range(rnd.randint(2, 9))]; ps = [p['id'] for p in P]
    E = [{'id': nid('e'), 'personId': rnd.choice(ps), 'group': rnd.choice(gs), 'balance': 1, 'marks': {}} for _ in range(rnd.randint(1, 10))]; es = [x['id'] for x in E]
    return {'groups': G, 'people': P, 'enrollments': E, 'events': [ev(gs, ps, es) for _ in range(rnd.randint(0, 40))], 'marketingShares': {}, 'migs': {}}


def mutate(d, big):
    c = json.loads(json.dumps(d)); gs = [g['name'] for g in c['groups']] or ['Yoq']; ps = [p['id'] for p in c['people']] or ['px']; es = [e['id'] for e in c['enrollments']] or ['ex']
    if rnd.random() < (.8 if big else .4):
        for e in c['enrollments']:
            if rnd.random() < .3: e.setdefault('marks', {})['2026-12-0' + str(rnd.randint(1, 9))] = 'present'
            if rnd.random() < .05: e['group'] = rnd.choice(gs)
        for g in c['groups']:
            if rnd.random() < .2: g['module'] = rnd.randint(1, 12)
            if rnd.random() < .1: g['branch'] = rnd.choice(BR)
            if rnd.random() < .1: t = rnd.choice(TE); g['teacher'] = t[0]; g.pop('teacherId', None)
        if rnd.random() < .2: c['groups'].insert(rnd.randint(0, len(c['groups'])), grp())
        if rnd.random() < .2: c['people'].append({'id': nid('p'), 'name': 'Y', 'phone': '2'})
        if rnd.random() < .2: c['enrollments'].append({'id': nid('e'), 'personId': rnd.choice(ps), 'group': rnd.choice(gs), 'balance': 3})
        if rnd.random() < .1 and c['enrollments']: c['enrollments'].pop(rnd.randrange(len(c['enrollments'])))
    if rnd.random() < .8:
        c['events'] = [e for e in c['events'] if rnd.random() > .06]
        for e in c['events']:
            if rnd.random() < .06: e['n'] = rnd.randint(10, 99)
            if rnd.random() < .02: e['group'] = rnd.choice(gs)
            if rnd.random() < .02: e['at'] = at()
        for _ in range(rnd.randint(0, 3)): c['events'].append(ev(gs, ps, es))
    return c


core = lambda d: {k: v for k, v in d.items() if k != 'events'}
byid = lambda d: {e['id']: e for e in d['events']}
def atn(e): a = e.get('at') or ''; return int(a[11:23].replace(':', '').replace('.', '')) if len(a) == 24 else 0
def compose(base, r):
    if r['full']: return {**r['core'], 'events': r['events']}
    up = {e['id']: e for e in r['events']}; gone = set(r['gone']); out = []
    for e in base['events']:
        if e['id'] in up: out.append(up.pop(e['id']))
        elif e['id'] not in gone: out.append(e)
    return {**(r['core'] if r['core'] is not None else core(base)), 'events': out + [e for e in r['events'] if e['id'] in up]}


REC = set(); CL = {}; st = dict(steps=0, full=0, delta=0, put=0, fix=0, coreret=0, conf=0, recreate=0, rej=0); bad = []
def pull(w):
    c = CL.get(w) or {'v': 0, 'd': {'events': []}}
    r = json.loads(psql(sess(w) + f"select public.ds_pull({c['v']},{len(c['d']['events'])},{sum(atn(e) for e in c['d']['events'])})")); d = compose(c['d'], r); st['full' if r['full'] else 'delta'] += 1
    leg = get(w, DS)
    if d != leg:
        # o'chirilib qayta qo'shilgan hodisaning faqat O'RNI farq qilishi mumkin (bitta saqlashda yangi hodisa bilan birga); mazmuni emas
        rest = lambda x: [e for e in x['events'] if e['id'] not in REC]
        if core(d) == core(leg) and byid(d) == byid(leg) and rest(d) == rest(leg): st['tartib'] = st.get('tartib', 0) + 1
        else: bad.append(('pull', w, c['v'], r['version'], r['full'], sorted(set(byid(d)) ^ set(byid(leg))), core(d) == core(leg), byid(d) == byid(leg)))
    CL[w] = {'v': r['version'], 'd': d}


def push(w, big):
    c = CL[w]; m = mutate(c['d'], big); 
    if rnd.random() < .06 and st['rm']: m['events'].append(st['rm'].pop()); REC.add(m['events'][-1]['id']); st['recreate'] += 1
    b0, b1 = byid(c['d']), byid(m); up = [e for e in m['events'] if b0.get(e['id']) != e]; dl = [i for i in b0 if i not in b1]; st['rm'] += [b0[i] for i in dl if w == 'dir'][:1]
    cc = None if core(m) == core(c['d']) else core(m); full = fulld()
    exp = json.loads(psql(sess(w) + f"select public.tmerge({q(full)},{q(m)})"))
    rc, o, e = psql(sess(w) + f"select public.ds_put({c['v']},{'null' if cc is None else q(cc)},{q(up)},{q(dl)})", check=False)
    if rc:
        if 'conflict' in e: st['conf'] += 1; return pull(w)
        bad.append(('put', w, e[:300])); return
    r = json.loads(o); st['put'] += 1; now = fulld()
    if core(now) != core(exp) or byid(now) != byid(exp): bad.append(('merge', w, core(now) == core(exp), sorted(set(map(str, byid(now).items())) ^ set(map(str, byid(exp).items())))[:4]))
    if (now == full) != (int(r['version']) == c['v']): bad.append(('versiya', w, r, c['v']))
    if r['core'] is not None: st['coreret'] += 1; m = {**r['core'], 'events': m['events']}
    leg = get(w, DS)
    if r['fix']: st['fix'] += 1; CL[w] = {'v': 0, 'd': {'events': []}}; return pull(w)
    if core(m) != core(leg) or byid(m) != byid(leg): st['scope'] = st.get('scope', 0) + 1; ok_scope = core(m) == core(leg)  # doira o'zgargan (guruh boshqa filial/ustozga o'tgan)
    if (core(m) != core(leg)): bad.append(('javobdagi o‘zak haqiqiysi emas', w))
    CL[w] = {'v': int(r['version']), 'd': m}


st['rm'] = []; t0 = time.time(); ROUNDS = int(os.environ.get('ROUNDS', '9')); STEPS = 34
for rr in range(ROUNDS):
    psql("truncate app_private.app_state_store, app_private.ds_events"); st['rm'] = []; CL.clear()
    psql("insert into app_private.app_state_store(key,data,version) values " + ",".join("('%s',%s,1)" % (k, q(v)) for k, v in {**D, DS: mkds()}.items()))
    for w in ('dir', 'mgr', 'teacher', 'sup'): pull(w)
    for s in range(STEPS):
        w = rnd.choice(['dir', 'mgr', 'mgr', 'teacher', 'teacher', 'sup']); st['steps'] += 1
        if w == 'sup' or rnd.random() < .5: pull(w)
        if w != 'sup' and rnd.random() < .8: push(w, rnd.random() < .5)
        if len(bad) > 3: break
    if len(bad) > 3: break
st.pop('rm'); print('  ', st, f'{time.time() - t0:.0f}s')
ok(f"{st['steps']} qadam: ds_pull = eski to‘liq ko‘rinish, ds_put = eski birlashtirish natijasi", not bad, json.dumps(bad[:2], ensure_ascii=False)[:1500])
ok('sinov haqiqatan turli holatlarni qamradi', st['delta'] > 40 and st['full'] > 5 and st['put'] > 60 and st['conf'] > 5 and st['recreate'] > 0, st)

print('— HIMOYA —')
reset(); psql("truncate app_private.ds_events"); reset2 = lambda dd: (psql("truncate app_private.app_state_store, app_private.ds_events"), psql("insert into app_private.app_state_store(key,data,version) values " + ",".join("('%s',%s,1)" % (k, q(v)) for k, v in {**D, DS: dd}.items())))
big = {**D[DS], 'events': [{'id': f'b{i}', 'type': 'note', 'group': 'G1', 'n': i} for i in range(500)]}; reset2(big)
r = put('dir', DS, {**big, 'events': big['events'][:100]}); ok('eski yo‘l: birdan 400 ta hodisa yo‘qolishi rad etiladi', not r[0] and 'rad etildi' in r[1], r)
rc, o, e = psql(sess('dir') + f"select public.ds_put(1,null,'[]',{q([f'b{i}' for i in range(400)])})", check=False); ok('yangi yo‘l: birdan 400 ta hodisa yo‘qolishi rad etiladi', rc != 0 and 'rad etildi' in e, e)
ok('hodisalar joyida', len(fulld()['events']) == 500)
rc, o, e = psql(f"update app_private.app_state_store set data=jsonb_set(data,'{{events}}',data->'events'||'[]') where key='{DS}'", check=False); ok('eskicha SQL (qatordagi events) bo‘limni bo‘shatib yubora olmaydi', rc != 0 and 'ds_full' in e and len(fulld()['groups']) == 3, e)
psql(f"update app_private.app_state_store set data=jsonb_set(app_private.ds_full(data),'{{events}}',app_private.ds_full(data)->'events'||'[{{\"id\":\"sql1\",\"type\":\"note\"}}]') where key='{DS}'"); ok('to‘g‘ri SQL: ds_full orqali hodisa qo‘shiladi', len(fulld()['events']) == 501); psql(f"update app_private.app_state_store set data=jsonb_set(app_private.ds_full(data),'{{events}}',{q(big['events'])}), version=1 where key='{DS}'"); psql(f"update app_private.app_state_store set version=1 where key='{DS}'")
psql(f"update app_private.app_state_store set data=jsonb_set(data,'{{migs}}','{{\"z\":1}}') where key='{DS}'"); d = fulld()
ok('SQL bilan o‘zakni tuzatish: hodisalar tegilmaydi, versiya o‘zi oshadi', len(d['events']) == 500 and d['migs'] == {'z': 1} and psql(f"select version from app_private.app_state_store where key='{DS}'") == '2')
psql(f"begin; set local app.ds_bulk='on'; update app_private.app_state_store set data={q({**big, 'events': big['events'][:10]})} where key='{DS}'; commit"); ok('zaxiradan tiklash (ataylab, app.ds_bulk) ishlaydi', len(fulld()['events']) == 10)
# parol himoyasi kabi server tuzatishi: brauzer haqiqiy qiymatni darhol oladi
psql("""create function app_private.tpin() returns trigger language plpgsql as $$ begin new.data := jsonb_set(new.data,'{people,0,pin}','"7777"'); return new; end $$; create trigger st_pin_guard before update on app_private.app_state_store for each row when (new.key='newActionDirectorSharedV1') execute function app_private.tpin()""")
reset2(big); cc = json.loads(json.dumps(core(big))); cc['people'][0]['pin'] = '0000'; r = json.loads(psql(sess('dir') + f"select public.ds_put(1,{q(cc)})")); ok('server parolni qaytarsa — javobda haqiqiy o‘zak keladi', r['version'] == 2 and r['core'] and r['core']['people'][0]['pin'] == '7777', r and r['version'])
psql("drop trigger st_pin_guard on app_private.app_state_store")
r = json.loads(psql(sess('dir') + "select public.ds_put(2,null,'[{\"id\":\"b1\",\"type\":\"note\",\"group\":\"G1\",\"n\":1}]')")); ok('hech narsa o‘zgarmasa — versiya oshmaydi', r['version'] == 2 and not r['fix'], r)
rc, o, e = psql(sess('dir') + "select public.ds_put(2,null,'[{\"type\":\"note\"}]')", check=False); ok('id siz hodisa rad etiladi', rc != 0 and 'id' in e, e)
rc, o, e = psql(sess('dir') + "select public.ds_put(1,null,'[{\"id\":\"zz\"}]')", check=False); ok('eski versiya — konflikt (40001)', rc != 0 and 'conflict' in e, e)
psql('select app_private.take_daily_backup()'); ok('kechki zaxira to‘liq (hodisalari bilan)', json.loads(psql(f"select data::text from app_private.daily_backups where key='{DS}' order by id desc limit 1")) == fulld())

print('— QAYTARISH —')
reset2(D[DS]); psql(sess('dir') + "select public.ds_put(1,null,'[{\"id\":\"q1\",\"group\":\"G1\"}]','[\"v3\"]')"); f0 = fulld(); w0 = {w: get(w, DS) for w in views}
psql(f=BACK); ok('rollback: ma’lumot to‘liq qaytdi, har rol avvalgidek', fulld() == f0 and store(DS) == f0 and all(get(w, DS) == w0[w] for w in w0))
ok('rollback: funksiyalar va ko‘rinish avvalgi matnda', md() == OLD and psql("select pg_get_viewdef('public.app_state'::regclass)||coalesce(array_to_string((select reloptions from pg_class where oid='public.app_state'::regclass),','),'')") == VW and psql("select count(*) from pg_proc where proname in('ds_pull','ds_put','ds_ev','ds_full','st_ds_split')") == '0')
psql(f=MIG); ok('qayta qo‘llash ham ishlaydi', fulld() == f0)
print(f'OK {OKN[0]}, FAIL {OKN[1]}'); sys.exit(1 if OKN[1] else 0)
