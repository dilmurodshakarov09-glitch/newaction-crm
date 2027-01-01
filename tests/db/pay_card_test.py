#!/usr/bin/env python3
"""tools/sql/2027-01-pay-card.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot va soxta karta raqamlari.
python3 tests/db/pay_card_test.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55481'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
psql("create or replace function app_private.d9(t text) returns text language sql immutable as $$ select right(regexp_replace(coalesce(t,''),'\\D','','g'),9) $$")
psql("""create or replace function app_private.student_pid() returns text language sql stable security definer set search_path to '' as $$
 select x->>'id' from app_private.app_state_store s cross join lateral jsonb_array_elements(coalesce(s.data->'people','[]'::jsonb)) x
 where s.key='newActionDirectorSharedV1' and app_private.current_role()='student' and app_private.d9(x->>'phone')=app_private.d9((select phone from public.profiles where id=(select auth.uid())))
   and length(app_private.d9(x->>'phone'))=9 limit 1 $$""")  # production'dagi ta'rif
F = os.path.join(SQ, '2027-01-pay-card.sql'); BK = os.path.join(SQ, '2027-01-pay-card.rollback.sql')
psql(f=F); psql(f=F); ok('migratsiya ikki marta ham xatosiz', True)
A, B, C = '0000111122223333', '4444555566667777', '8888999900001111'  # aniq soxta
E = lambda i, p, g, s='Faol': {'id': i, 'personId': p, 'group': g, 'status': s}
DS_ = D['newActionDirectorSharedV1']
DS_['people'] = [{'id': f'p{i}', 'name': n, 'phone': f'+998 91 000 00 0{i}'} for i, n in enumerate(['Aziz', 'Bek', 'Ikki', 'Arx', 'Yoq'], 1)]
DS_['enrollments'] = [E('e1', 'p1', 'G1'), E('e2', 'p2', 'G2'), E('e3', 'p3', 'G1'), E('e4', 'p3', 'G2'), E('e5', 'p4', 'G2', 'Arxiv'), E('e6', 'p1', 'G2', 'Arxiv')]
psql("update app_private.app_state_store set data=$j$%s$j$::jsonb where key='newActionDirectorSharedV1'" % json.dumps(DS_, ensure_ascii=False))
for i in range(1, 6):
    U[f's{i}'] = f'99999999-0000-0000-0000-00000000000{i}'; psql(f"insert into public.profiles(id,role,full_name,phone) values('{U[f's{i}']}','student','S{i}','+99891000000{i}')")
U['adm'] = '99999999-0000-0000-0000-0000000000a1'; psql(f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{U['adm']}','admin','{B26}','Adm','+998907070707')")


def sess(w): return f"set role authenticated; set request.jwt.claims='{json.dumps({'sub': U[w], 'role': 'authenticated'})}'; set request.jwt.claim.sub='{U[w]}';"
def rpc(w, q):
    rc, o, e = psql(sess(w) + 'select ' + q, check=False)
    return json.loads(o) if rc == 0 and o[:1] in '[{' else o if rc == 0 else 'ERR ' + e
def put(w, br, num, hol='TEST EGASI'): return rpc(w, f"public.pay_card_set($t${br}$t$,$t${num}$t$,$t${hol}$t$)")
bad = lambda r: str(r).startswith('ERR')
mine = lambda w: rpc(w, 'public.pay_card_my()')
cards = lambda: {c['branch']: c for c in rpc('dir', 'public.pay_cards_get()')['cards']}

ok('boshida karta yo‘q: o‘quvchiga bo‘sh ro‘yxat', mine('s1') == [], mine('s1'))
ok('boshida direktor ikkala filialni bo‘sh ko‘radi', {k: v['num'] for k, v in cards().items()} == {'21-mikrorayon': '', '26-mikrorayon': ''}, cards())
for w in ['mgr', 'adm', 'teacher', 'sup', 'mk', 's1']:
    ok(f'{w}: karta yoza olmaydi va ro‘yxatni ko‘rmaydi', bad(put(w, '26-mikrorayon', A)) and 'faqat direktor' in put(w, '26-mikrorayon', A) and bad(rpc(w, 'public.pay_cards_get()')), put(w, '26-mikrorayon', A))
ok('rad etilganlardan keyin jadval bo‘sh', psql('select count(*) from app_private.pay_cards') == '0')
r = put('dir', '26-mikrorayon', '0000 1111 2222 3333', "  Test   Egasi ")
ok('direktor yozdi: bo‘shliqlar tozalandi', not bad(r) and cards()['26-mikrorayon']['num'] == A and cards()['26-mikrorayon']['holder'] == 'Test Egasi', r)
ok('o‘quvchi o‘z filiali kartasini ko‘radi', mine('s1') == [{'branch': '26-mikrorayon', 'num': A, 'holder': 'Test Egasi'}], mine('s1'))
ok('boshqa filial o‘quvchisida hali yo‘q', mine('s2') == [] and mine('s4') == [], mine('s2'))
put('dir', '21-Mikrorayon', B, 'Boshqa Egasi')
ok('filial nomi katta harfda ham bitta yozuv', len(cards()) == 2 and mine('s2') == [{'branch': '21-mikrorayon', 'num': B, 'holder': 'Boshqa Egasi'}], mine('s2'))
ok('ikki filialda o‘qisa ikkalasi', [x['num'] for x in mine('s3')] == [B, A], mine('s3'))
ok('arxivdagi yozilish faol o‘quvchiga qo‘shilmaydi', len(mine('s1')) == 1)
ok('faqat arxivda bo‘lsa (qarzdor) o‘sha filial kartasi', [x['num'] for x in mine('s4')] == [B], mine('s4'))
ok('guruhi yo‘q o‘quvchi: bo‘sh', mine('s5') == [])
ok('xodim pay_card_my dan hech narsa olmaydi', all(mine(w) == [] or bad(mine(w)) for w in ['mgr', 'adm', 'teacher', 'sup', 'mk', 'dir']))
for n, h, br in [('123', 'X Y', '26-mikrorayon'), ('00001111222233334', 'X Y', '26-mikrorayon'), ('0000111122223a33', 'X Y', '26-mikrorayon'), (C, ' ', '26-mikrorayon'), (C, 'x' * 61, '26-mikrorayon'), (C, 'X Y', 'Yo‘q filial'), (C, 'X Y', '')]:
    ok(f'noto‘g‘ri kiritish rad: {n[:17]!r} / {h[:5]!r} / {br!r}', bad(put('dir', br, n, h)), put('dir', br, n, h))
ok('rad etilgandan keyin eski karta joyida', mine('s1')[0]['num'] == A)
n0 = int(psql('select count(*) from app_private.pay_card_log'))
put('dir', '26-mikrorayon', A, 'Test Egasi'); ok('o‘zgarmagan karta tarixga yozilmaydi', int(psql('select count(*) from app_private.pay_card_log')) == n0 == 2)
put('dir', '26-mikrorayon', C, 'Yangi Egasi'); L = rpc('dir', 'public.pay_cards_get()')['log']
ok('almashtirish tarixda: kim, qachon, eski → yangi', L[0]['branch'] == '26-mikrorayon' and L[0]['old'] == A and L[0]['new'] == C and L[0]['holder'] == 'Yangi Egasi' and L[0]['by'] and L[0]['at'], L[0])
ok('o‘quvchida darhol yangisi', mine('s1')[0]['num'] == C)
put('dir', '26-mikrorayon', '', ''); ok('bo‘sh saqlansa: o‘quvchida chiqmaydi, tarixda qoldi', mine('s1') == [] and [x['num'] for x in mine('s3')] == [B] and rpc('dir', 'public.pay_cards_get()')['log'][0]['new'] == '', mine('s1'))
ok('jadval va tarix brauzerdan yopiq (direktorga ham), kirmagan rad', all(psql(q, check=False)[0] != 0 for q in [sess('dir') + 'select * from app_private.pay_cards', sess('dir') + "update app_private.pay_cards set num='1'", sess('s1') + 'select * from app_private.pay_card_log',
   'set role anon; select public.pay_card_my()', f"set role anon; select public.pay_card_set('26-mikrorayon','{A}','X')", 'set role anon; select public.pay_cards_get()']))
psql(f"update public.profiles set active=false where id='{U['dir']}'"); ok('yopilgan direktor hisobi yoza olmaydi', bad(put('dir', '26-mikrorayon', A))); psql(f"update public.profiles set active=true where id='{U['dir']}'")
psql(f=BK); ok('rollback: funksiyalar yo‘q, karta va tarix saqlangan', psql("select count(*) from pg_proc where proname like 'pay_card%'") == '0' and psql('select count(*) from app_private.pay_card_log') == '4')
psql(f=F); ok('qayta qo‘yilsa ma’lumot joyida', mine('s2')[0]['num'] == B)
print(f'{OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
