#!/usr/bin/env python3
"""tools/sql/2026-12-supporter-group-scores.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot. python3 tests/db/sup_group_scores_test.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55473'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
psql(f=MG); psql(f=os.path.join(SQ, '2026-12-supporter-group-scores.sql'))
D['newActionStudentAppV1'] = {'u': {'p1': {'attempts': [{'id': 'a1', 'group': 'G1', 'mod': 3, 'sec': 'Grammar 1', 'score': 4, 'det': ['maxfiy'], 'at': 'x'}, {'id': 'a2', 'group': 'G1', 'mod': 3, 'sec': 'Writing', 'score': 2, 'workId': 'w1'}, {'id': 'a3', 'group': 'G9', 'mod': 1, 'sec': 'Reading', 'score': 9}]}, 'p2': {'attempts': [{'group': 'G2', 'mod': 1, 'sec': 'Reading', 'score': 8}]}}}
D['newActionStudentWorksV1'] = {'items': [{'id': 'w1', 'group': 'G1', 'studentId': 'p1', 'score': 7, 'text': 'insho matni'}]}
D['newActionWordTestV1'] = {'u': {'p1': {'0|3': {'passed': True}, '0|2': {'passed': True, 'bonus': False}, '0|1': {'passed': False}}}}
reset()
def call(who, g):
    rc, o, e = psql(sess(who) + f"select public.sup_group_scores('{g}')", check=False); return json.loads(o) if rc == 0 else 'ERR ' + e
r = call('sup', 'G1')
ok('o‘z filiali guruhi: ballar, ustoz bahosi, lug‘at bonusi', isinstance(r, dict) and set(r) == {'p1'} and [(x['mod'], x['sec'], x['score'], x['ws']) for x in r['p1']['a']] == [(3, 'Grammar 1', 4, None), (3, 'Writing', 2, 7)] and r['p1']['b'] == ['0|3'], r)
ok('javob tafsiloti va insho matni berilmaydi', 'maxfiy' not in json.dumps(r) and 'insho' not in json.dumps(r))
ok('ishlanmagan guruh: xatosiz bo‘sh', call('sup', 'G3') == {'p3': {'a': [], 'b': []}}, call('sup', 'G3'))
ok('boshqa filial guruhi / yo‘q guruh: rad', all(str(call('sup', g)).startswith('ERR') for g in ['G2', 'G9']))
ok('filialsiz supporter, o‘qituvchi, mobilograf, menejer: rad', all(str(call(w, 'G1')).startswith('ERR') for w in ['nobr', 'teacher', 'mk', 'mgr']))
rc, o, e = psql("set role anon; select public.sup_group_scores('G1')", check=False); ok('kirmagan foydalanuvchi: rad', rc != 0)
psql("delete from app_private.app_state_store where key in ('newActionStudentAppV1','newActionStudentWorksV1','newActionWordTestV1')")
ok('kalitlar hali yo‘q bo‘lsa ham ishlaydi', call('sup', 'G1') == {'p1': {'a': [], 'b': []}})
psql(f=os.path.join(SQ, '2026-12-supporter-group-scores.rollback.sql')); ok('rollback', psql("select count(*) from pg_proc where proname='sup_group_scores'") == '0')
print(f'{OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
