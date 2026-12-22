#!/usr/bin/env python3
"""tools/sql/2026-12-lesson-rating.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot. Ustoz har darsga qo'ygan 0–35 ball (examRating, lesson:true):
birinchi yozuv, faqat o'z guruhi, umumiy reyting, o'quvchi faqat o'zinikini ko'radi, rollback. Ishga tushirish: python3 tests/db/lesson_rating_test.py"""
import json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55471'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
DS = 'newActionDirectorSharedV1'
psql(f=MG); psql(f=os.path.join(H, 'save_load_prod.sql'))
psql("create function public.student_state() returns jsonb language sql as 'select null::jsonb'; create function public.student_state_since(p_known jsonb) returns jsonb language sql as 'select null::jsonb'")
psql(f=os.path.join(SQ, '2026-12-save-load.sql'))
psql("""create table if not exists app_private.daily_backups(id bigint generated always as identity, taken_at timestamptz default now(), kind text, key text, data jsonb, version bigint)""")
for t in ['students', 'enrollments', 'payments', 'attendance', 'manual_grades', 'daily_points', 'leads', 'expenses', 'study_groups', 'rooms', 'holidays']: psql(f'create table if not exists public.{t}(id int)')
rt = open(os.path.join(SQ, '2026-12-daily-backups-retention.sql'), encoding='utf8').read(); i = rt.lower().index('create or replace function app_private.take_daily_backup'); psql(rt[i:rt.index('$function$', rt.index('$function$', i) + 5) + 10])
MIG = os.path.join(SQ, '2026-12-ds-events.sql'); BACK = os.path.join(SQ, '2026-12-ds-events.rollback.sql')
psql(f=MIG)
S = '88888888-8888-8888-8888-888888888888'; U['stu'] = S; OC = 'newActionStudentOutcomesV1'
psql(f"insert into public.profiles(id,role,full_name,phone) values('{S}','student','Aziz','+998 91 111 22 33')"); psql("grant usage on schema public to authenticated")
D[DS]['people'][0]['phone'] = '+998911112233'; D[DS]['groups'][0].update(course='IELTS', direction='Ingliz tili'); D.pop(OC); D['newActionStudentAppV1'] = {'u': {}}
md = lambda: psql("select md5(prosrc) from pg_proc where proname='student_state_k'")
L = lambda g, p, d, n: {'id': f'L|{g}|{p}|{d}', 'lesson': True, 'examId': 'dars:' + d, 'studentId': p, 'group': g, 'date': d, 'pts': n}
stu = lambda: json.loads(psql(sess('stu') + 'select public.student_state()'))['keys'][OC]['data']
rat = lambda m='2026-12': {k: float(v) for k, v in (x.split('=') for x in psql(f"select string_agg(pid||'/'||grp||'='||pts,',') from app_private.rating_rows('{m}')").split(','))}
reset(); old = md(); NEW = os.path.join(SQ, '2026-12-lesson-rating.sql'); BK = os.path.join(SQ, '2026-12-lesson-rating.rollback.sql')
psql(f=BK); ok('rollback fayli = avvalgi matn', md() == old)
r = put('teacher', OC, {'examRating': [L('G1', 'p1', '2026-12-01', 30), L('G1', 'p1', '2026-12-03', 25), L('G2', 'p2', '2026-12-01', 35)]})
ok('ustoz: birinchi yozuv (kalit hali yo‘q edi) saqlandi, begona guruh ham kiritilmadi', r[0] and [x['date'] for x in store(OC)['examRating'] if x['group'] == 'G1'] == ['2026-12-01', '2026-12-03'] and not [x for x in store(OC)['examRating'] if x['group'] == 'G2'], (r, store(OC)))
ok('oldin: o‘quvchi ballarini olmaydi (muammo takrorlanadi)', 'examRating' not in stu())
psql(f=NEW)
r = put('t2' if False else 'dir', OC, {**store(OC), 'examRating': store(OC)['examRating'] + [L('G2', 'p2', '2026-12-01', 20)], 'finalExams': []}); ok('direktor yozuvi', r[0], r)
ok('o‘quvchi: faqat o‘z ballari', [(x['studentId'], x['pts']) for x in stu()['examRating']] == [('p1', 30), ('p1', 25)], stu())
ok('umumiy reyting: darslar yig‘indisi, o‘z guruhida', rat()['p1/G1'] == 55 and rat('2026-11')['p1/G1'] == 0, rat())
o = get('teacher', OC); ok('ustoz: faqat o‘z guruhi ballari', {x['group'] for x in o['examRating']} == {'G1'}, o)
o['examRating'] = [L('G1', 'p1', '2026-12-01', 10)]; r = put('teacher', OC, o); s = store(OC)['examRating']
ok('ustoz: ball o‘zgaradi/o‘chadi, boshqa guruh saqlanadi', r[0] and sorted((x['group'], x['pts']) for x in s) == [('G1', 10), ('G2', 20)] and rat()['p1/G1'] == 10, (r, s))
rc, o1, e1 = psql(sess('stu') + "select app_private.student_state_k('{}')", check=False); ok('ichki funksiya brauzerdan yopiq', rc != 0)
psql(f=BK); ok('rollback', md() == old and 'examRating' not in stu())
print(f'{OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
