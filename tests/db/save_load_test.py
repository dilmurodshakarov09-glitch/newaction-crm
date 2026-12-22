#!/usr/bin/env python3
"""tools/sql/2026-12-save-load.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot.
Yangi (tez) funksiyalar eskisi bilan BIR XIL natija berishi 300 ta tasodifiy holatda solishtiriladi; ortiqcha yozuv to'xtashi va rollback tekshiriladi.
Ishga tushirish: python3 tests/db/save_load_test.py"""
import json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55463'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
DS = 'newActionDirectorSharedV1'; LG = 'newActionStudentLedgerV1'; PB = 'newActionStaffRatingPubV1'
psql(f=MG); RBK = os.path.join(SQ, '2026-12-save-load.rollback.sql'); NEW = os.path.join(SQ, '2026-12-save-load.sql')
psql(f=os.path.join(H, 'save_load_prod.sql'))
psql("create function public.student_state() returns jsonb language sql as 'select null::jsonb'; create function public.student_state_since(p_known jsonb) returns jsonb language sql as 'select null::jsonb'")
psql(f=RBK)
FNS = ['app_private.st_ds_merge_branch', 'app_private.st_ds_scope', 'app_private.st_ds_view', 'public.state_put', 'public.student_state', 'public.student_state_since']
PRODM = dict(zip(FNS, ['16f2bada7314cf0ac4720d57c749a2b4', 'c9630a018c732c9b32302f0ccdc3b3ae', '95ea704f64261ea355f75cc7b32ceda3', '567912cede19dfa3044faa89218e9594', '8c1cc721d195c4cc47330d225d73adcc', '3978e3e733f28838910356b1b08ae20d']))
md5s = lambda: {k: v for k, v in (x.split('=') for x in psql("select string_agg(n.nspname||'.'||p.proname||'='||md5(p.prosrc),',') from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in('public','app_private')").split(',')) if k in PRODM}
ok('rollback fayli = production matni (md5)', md5s() == PRODM, {k: md5s().get(k) for k in PRODM if md5s().get(k) != PRODM[k]})
# eski nusxa oldf sxemasida
t = open(RBK, encoding='utf8').read().replace('begin;', '', 1); t = t[:t.index('drop function')]
for f in ['st_ds_merge_branch', 'st_ds_scope', 'st_ds_view']: t = t.replace('app_private.' + f + '(', 'oldf.' + f + '(')
t = t.replace('FUNCTION public.student_state(', 'FUNCTION oldf.student_state(').replace('public.student_state()', 'oldf.student_state()').replace('FUNCTION public.student_state_since(', 'FUNCTION oldf.student_state_since(').replace('FUNCTION public.state_put(', 'FUNCTION oldf.state_put(')
fp = os.path.join(T, 'old.sql'); open(fp, 'w', encoding='utf8').write('create schema oldf;\nset check_function_bodies=off;\n' + t); os.chmod(fp, 0o644)
psql(f=fp); psql(f=NEW)
ok('eski nusxalar oldf sxemasida, yangi funksiyalar qo‘llandi', psql("select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='oldf'") == '6' and all(md5s()[k] != PRODM[k] for k in PRODM))
rnd = random.Random(7); BR = ['26-mikrorayon', '21-Mikrorayon ', '21-mikrorayon', 'Markaz', None, '']
maybe = lambda p, d: d if rnd.random() < p else {}


def mk(scale=1):
    G = [{**({'name': f'G{i}'} if rnd.random() < .97 else {}), 'branch': rnd.choice(BR), 'price': i, 'teacher': 'T'} for i in range(rnd.randint(0, 8))]
    gn = [g.get('name') for g in G] + ['Yoq', '', None]
    P = [{'id': f'p{i}', 'name': f'N{i}', **maybe(.7, {'pin': rnd.choice(['1111', '2222', None])}), 'phone': f'+99890{i:07d}'} for i in range(rnd.randint(0, 14))]
    E = [{'id': f'e{i}', 'personId': f'p{rnd.randint(0, 15)}', 'group': rnd.choice(gn), 'balance': rnd.randint(-5, 5), **maybe(.3, {'payPromise': 'x', 'discount': 5})} for i in range(rnd.randint(0, 16))]
    V = [{**({'id': f'v{i}'} if rnd.random() < .95 else {}), 'type': 'n', 't': i, **maybe(.5, {'group': rnd.choice(gn)}), **maybe(.4, {'branch': rnd.choice(BR)}), **maybe(.5, {'personId': f'p{rnd.randint(0, 16)}'}), **maybe(.4, {'enrollmentId': f'e{rnd.randint(0, 18)}'})} for i in range(rnd.randint(0, 30) * scale)]
    if rnd.random() < .1 and V: V.append({**V[0], 'dup': 1})
    if rnd.random() < .1 and P: P.append({**P[0], 'dup': 1})
    d = {'groups': G, 'people': P, 'enrollments': E, 'events': V, 'marketingShares': {'a': 1}, 'migs': {}}
    for k in list(d):
        if rnd.random() < .03: del d[k]
    return d


def mutate(d):
    c = json.loads(json.dumps(d))
    for k in ('groups', 'people', 'enrollments', 'events'):
        a = c.get(k)
        if a is None: continue
        a = [x for x in a if rnd.random() > .12]
        for x in a:
            if rnd.random() < .3: x['balance' if k == 'enrollments' else 'z'] = rnd.randint(1, 99)
            if rnd.random() < .1: x['group' if k != 'groups' else 'branch'] = rnd.choice(['G0', 'G1', 'G2'] if k != 'groups' else BR)
            if k == 'people' and rnd.random() < .4: x.pop('pin', None)
        for j in range(rnd.randint(0, 3)):
            n = {'groups': {'name': f'NG{j}', 'branch': rnd.choice(BR)}, 'people': {'id': f'np{j}', 'pin': '9'}, 'enrollments': {'id': f'ne{j}', 'personId': 'np0', 'group': rnd.choice(['G0', 'G1', 'G3', 'NG0', 'Yoq']), 'balance': 9, 'discount': 1}, 'events': {'id': f'nv{j}', 'group': rnd.choice(['G0', 'G1', 'NG0'])}}[k]
            a.insert(rnd.randint(0, len(a)), n)
        if rnd.random() < .06 and a: a.append(json.loads(json.dumps(a[0])))
        c[k] = a
    if rnd.random() < .1: c['yangi'] = 1
    return c


q = lambda o: "$j$" + json.dumps(o, ensure_ascii=False) + "$j$::jsonb"
N = 300; rows = []; b = "'26-mikrorayon'"; reals = """'["26-mikrorayon","21-mikrorayon","markaz"]'::jsonb"""
for i in range(N):
    d = mk(); c = mutate(d); rows.append(f"({i},{q(d)},{q(c)})")
fp = os.path.join(T, 'fz.sql'); open(fp, 'w', encoding='utf8').write('create table public.fz(i int, d jsonb, c jsonb); insert into public.fz values ' + ',\n'.join(rows) + ';'); os.chmod(fp, 0o644); psql(f=fp)
for nm, old, new in [
    ('ko‘rinadigan doira (scope)', f'oldf.st_ds_scope(d,{b},{reals})', f'app_private.st_ds_scope(d,{b},{reals})'),
    ('filial ko‘rinishi (view)', f'oldf.st_ds_view(d,{b},{reals})', f'app_private.st_ds_view(d,{b},{reals})'),
    ('filial saqlashi (merge)', f'oldf.st_ds_merge_branch(d,c,{b},{reals})', f'app_private.st_ds_merge_branch(d,c,{b},{reals})')]:
    # Nomsiz guruh: eski merge'da ro'yxatga NULL tushib, hodisa o'zgarishi tasodifan rad etilardi (production'da nomsiz guruh yo'q) — bu holatlar alohida
    nn = "not exists(select 1 from jsonb_array_elements(coalesce(d->'groups','[]')) g where g->>'name' is null)" if 'merge_branch' in old else 'true'
    bad = psql(f"select coalesce(string_agg(i::text,','),'') from (select i, {old} o, {new} n from public.fz where {nn}) z where o is distinct from n")
    same = psql(f"select count(distinct {new}) from public.fz")
    ok(f'{nm}: {N} tasodifiy holatda natija avvalgidek (har xil natija: {same})', bad == '' and int(same) > 50, bad[:200])
    if bad: i = bad.split(',')[0]; print('   ', psql(f"select {old} from public.fz where i={i}")[:900]); print('   ', psql(f"select {new} from public.fz where i={i}")[:900])
# --- state_put: avtomatik nusxalar
psql("grant usage on schema public to authenticated")
ver = lambda k: int(psql(f"select version from app_private.app_state_store where key='{k}'"))
D0 = store(LG); full = {'at': 1, 'by': {'p1': {'balance': 5}, 'p2': {'balance': 6}}}
put('dir', LG, full); v = ver(LG)
r = put('dir', LG, {**full, 'at': 999}); ok('balans nusxasi: faqat vaqti yangi — yozilmadi, versiya oshmadi', r[0] and ver(LG) == v and r[1] == str(v) and store(LG)['at'] == 1, (r, ver(LG)))
r = put('mgr', LG, {'at': 5, 'by': {'p1': {'balance': 5}}}); ok('menejer: o‘z filiali nusxasi bir xil — yozilmadi', r[0] and ver(LG) == v, (r, ver(LG)))
r = put('mgr', LG, {'at': 5, 'by': {'p1': {'balance': 7}}}); ok('haqiqiy o‘zgarish yoziladi, boshqa filialniki qoladi', r[0] and ver(LG) == v + 1 and store(LG)['by'] == {'p1': {'balance': 7}, 'p2': {'balance': 6}}, store(LG))
v = ver('newActionTasksV2'); r = put('dir', 'newActionTasksV2', {**store('newActionTasksV2'), 'at': 5}); ok('boshqa bo‘limlarda «at» farqi ham yoziladi', ver('newActionTasksV2') == v + 1)
r = put('dir', LG, full, ver=1); ok('eski versiya bilan yozish — avvalgidek konflikt', not r[0] and 'conflict' in r[1], r)
# --- o'quvchi holati
S = '88888888-8888-8888-8888-888888888888'; U['stu'] = S
psql(f"insert into public.profiles(id,role,full_name,phone) values('{S}','student','Aziz','+998 91 111 22 33')")
psql(f"update app_private.app_state_store set data=jsonb_set(data,'{{people,0,phone}}','\"+998911112233\"') where key='{DS}'")
psql("insert into app_private.app_state_store(key,data,version) values('newActionWordTestV1','{\"u\":{\"p1\":{\"a\":1},\"p2\":{\"a\":2}}}',3),('newActionSpeakAudioV1','{\"p1|x\":1,\"p2|y\":2}',2),('newActionDemoX','1',1) on conflict do nothing")
psql('grant usage on schema oldf to authenticated')
sj = lambda e: json.loads(psql(sess('stu') + 'select ' + e))
a, n = sj('oldf.student_state()'), sj('public.student_state()')
ok('o‘quvchi holati (to‘liq) avvalgidek', a == n and a['pid'] == 'p1' and len(a['keys']) >= 10, (a, n))
vs = {k: x['version'] for k, x in a['keys'].items()}
for nm, kn in [('hech narsa o‘zgarmagan', vs), ('bitta bo‘lim o‘zgargan', {**vs, DS: 0}), ('yarmi noma‘lum', {k: x for i, (k, x) in enumerate(vs.items()) if i % 2}), ('bo‘sh', {}), ('ortiqcha kalit', {**vs, 'newActionFinanceMockV1': 1})]:
    A, B = sj(f"oldf.student_state_since({q(kn)})"), sj(f"public.student_state_since({q(kn)})"); ok(f'student_state_since — {nm}: avvalgidek', A == B, (A, B))
rc, o, e = psql(sess('mgr') + 'select public.student_state()', check=False); ok('xodim o‘quvchi holatini ololmaydi (avvalgidek)', rc != 0 and 'topilmadi' in e, e)
rc, o, e = psql(sess('stu') + "select app_private.student_state_k('{}')", check=False); ok('ichki funksiya brauzerdan chaqirilmaydi', rc != 0 and 'permission denied' in e, e)
psql(f=RBK); ok('rollback production holatini qaytaradi', md5s() == PRODM and psql("select count(*) from pg_proc where proname in('st_idset','st_fldset','student_state_k')") == '0')
print(f'OK {OKN[0]}, FAIL {OKN[1]}'); sys.exit(1 if OKN[1] else 0)
