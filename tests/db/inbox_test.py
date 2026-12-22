#!/usr/bin/env python3
"""tools/sql/2026-12-inbox.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot. python3 tests/db/inbox_test.py"""
import json, os, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55474'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
psql("create or replace function app_private.d9(t text) returns text language sql immutable as $$ select right(regexp_replace(coalesce(t,''),'\\D','','g'),9) $$")
psql(f=MG); psql(f=os.path.join(SQ, '2026-12-inbox.sql')); psql(f=os.path.join(SQ, '2026-12-inbox.sql')); ok('migratsiya ikki marta ham xatosiz', True)
D['newActionDirectorSharedV1']['people'] = [{'id': 'p1', 'name': 'Aziz', 'phone': '+998 91 000 00 01'}, {'id': 'p2', 'name': 'Bek', 'phone': '+998910000002'}, {'id': 'p3', 'name': 'Dil', 'phone': '+998910000003'}, {'id': 'p4', 'name': 'Arx', 'phone': '+998910000004'}]
D['newActionDirectorSharedV1']['enrollments'].append({'id': 'e4', 'personId': 'p4', 'group': 'G1', 'status': 'Arxiv'})
reset()
for i, k in enumerate(['s1', 's2', 's3', 's4'], 1):
    U[k] = f'99999999-0000-0000-0000-00000000000{i}'; psql(f"insert into public.profiles(id,role,full_name,phone) values('{U[k]}','student','{['Aziz','Bek','Dil','Arx'][i-1]}','+99891000000{i}')")
U['adm21'] = '99999999-0000-0000-0000-0000000000a1'; psql(f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{U['adm21']}','admin','{B21}','Adm 21','+998907070707')")
R = {v: k for k, v in U.items()}
def rpc(who, q):
    rc, o, e = psql(sess(who) + 'select ' + q, check=False)
    return (json.loads(o) if o[:1] in '[{' else o) if rc == 0 else 'ERR ' + e
con = lambda w: {R[x['id']] for x in rpc(w, 'public.inbox_contacts()')}
def send(w, to, kind='shikoyat', text='salom', i=None): return rpc(w, f"public.inbox_send('{i or uuid.uuid4()}','{U[to]}','{kind}',$t${text}$t$)")
def reply(w, t, text='javob', i=None): return rpc(w, f"public.inbox_reply('{i or uuid.uuid4()}','{t}',$t${text}$t$)")
lst = lambda w: rpc(w, 'public.inbox_list()'); unr = lambda w: rpc(w, 'public.inbox_unread()')['n']
bad = lambda r: str(r).startswith('ERR')
ok('o‘quvchi (26, Ali guruhi): o‘z ustozi, 26 supporter/menejer, direktor', con('s1') == {'teacher', 'sup', 'mgr', 'dir'}, con('s1'))
ok('o‘quvchi (21): o‘z ustozi, 21 admini, direktor', con('s2') == {'t2', 'adm21', 'dir'}, con('s2'))
ok('o‘quvchi (26, 21 lik ustoz guruhi): ustozi ham chiqadi', con('s3') == {'t2', 'sup', 'mgr', 'dir'}, con('s3'))
ok('arxivdagi o‘quvchi: faqat direktor', con('s4') == {'dir'}, con('s4'))
ok('o‘qituvchi: o‘z o‘quvchilari va o‘z filiali xodimlari', con('teacher') == {'s1', 'sup', 'mgr', 'dir'}, con('teacher'))
ok('boshqa ustoz: 2 guruhining o‘quvchilari', con('t2') == {'s2', 's3', 'adm21', 'dir'}, con('t2'))
ok('supporter va menejer: filial o‘quvchilari', con('sup') == {'s1', 's3', 'teacher', 'mgr', 'dir'} and con('mgr') == {'s1', 's3', 'teacher', 'sup', 'dir'}, (con('sup'), con('mgr')))
ok('direktor: hamma, mobilograf yo‘q', con('dir') == set(U) - {'dir', 'mk', 's4'}, con('dir'))
ok('filialsiz supporter: faqat direktor; mobilograf: hech kim', con('nobr') == {'dir'} and con('mk') == set())
ok('kontaktlarda telefon yo‘q', '+998' not in json.dumps(rpc('dir', 'public.inbox_contacts()')))
i = str(uuid.uuid4()); t = send('s1', 'teacher', 'shikoyat', '  Dars kech boshlanyapti\nqarang  ', i)
ok('yuborildi, qayta yuborilsa nusxa yo‘q', not bad(t) and send('s1', 'teacher', 'shikoyat', 'x', i) == t and psql('select count(*) from app_private.inbox_msgs') == '1', t)
ok('ruxsatsiz oluvchi (boshqa filial, o‘quvchi, o‘ziga)', all(bad(send('s1', w)) for w in ['adm21', 't2', 's2', 's1', 'mk']))
ok('bo‘sh, juda uzun, noto‘g‘ri tur rad', bad(send('s1', 'dir', text='  \n ')) and bad(send('s1', 'dir', text='x' * 2001)) and bad(send('s1', 'dir', 'boshqa')))
l = lst('teacher'); ok('ustoz: kelgan xabar, yuboruvchi va guruhi', len(l) == 1 and l[0]['name'] == 'Aziz' and l[0]['sub'] == 'G1' and l[0]['role'] == 'student' and l[0]['new'] == 1 and not l[0]['out'] and unr('teacher') == 1, l)
ok('o‘quvchi: yuborilgan, hali o‘qilmagan', lst('s1')[0]['seen'] is False and unr('s1') == 0)
ok('begonalar (hatto direktor va menejer) ko‘rmaydi/yozmaydi', all(lst(w) == [] and bad(rpc(w, f"public.inbox_open('{t}')")) and bad(reply(w, t)) for w in ['dir', 'mgr', 'sup', 's2', 't2', 'mk']))
o = rpc('teacher', f"public.inbox_open('{t}')"); ok('ochildi: matn saqlangan, o‘qildi', o['msgs'][0]['text'] == 'Dars kech boshlanyapti\nqarang' and unr('teacher') == 0 and lst('s1')[0]['seen'] is True, o)
i = str(uuid.uuid4()); reply('teacher', t, 'Rahmat', i); reply('teacher', t, 'Rahmat', i)
o = rpc('s1', f"public.inbox_open('{t}')") if unr('s1') == 1 else {}; ok('javob keldi (bitta), tartibda', [(m['mine'], m['text']) for m in o.get('msgs', [])] == [(True, 'Dars kech boshlanyapti\nqarang'), (False, 'Rahmat')] and unr('s1') == 0, o)
t2 = send('dir', 's2', 'xabar'); ok('direktor → o‘quvchi, javob', unr('s2') == 1 and reply('s2', t2) == t2 and unr('dir') == 1)
ok('xodim → xodim', not bad(send('teacher', 'mgr', 'taklif')) and unr('mgr') == 1 and lst('mgr')[0]['role'] == 'teacher')
psql(f"update public.profiles set active=false where id='{U['s2']}'"); ok('yopilgan hisob: javob yozilmaydi, o‘zi kira olmaydi', bad(reply('dir', t2)) and bad(send('s2', 'dir')) and lst('s2') == [])
r = [send('s3', 'dir', text=str(n)) for n in range(41)]; ok('soatiga 40 tadan ko‘p emas', not any(bad(x) for x in r[:40]) and bad(r[40]))
ok('jadval brauzerdan yopiq, kirmagan foydalanuvchi rad', all(psql(q, check=False)[0] != 0 for q in [sess('dir') + 'select * from app_private.inbox_msgs', sess('dir') + 'select * from app_private.inbox_people()', 'set role anon; select public.inbox_unread()', 'set role anon; select public.inbox_contacts()']))
psql(f=os.path.join(SQ, '2026-12-inbox.rollback.sql')); ok('rollback: funksiyalar yo‘q, xabarlar saqlangan', psql("select count(*) from pg_proc where proname like 'inbox%'") == '0' and int(psql('select count(*) from app_private.inbox_msgs')) > 40)
print(f'{OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
