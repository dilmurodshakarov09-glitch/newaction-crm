#!/usr/bin/env python3
"""tools/sql/2026-12-supporter-limits.sql testi: vaqtinchalik lokal Postgres, soxta ma'lumot; brauzer qoidasi bilan solishtirish. python3 tests/db/supbook_limits_test.py"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
src = open(os.path.join(HERE, 'role_scope_test.py'), encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", "PORT='55476'")
exec(compile(src, os.path.join(HERE, 'role_scope_test.py'), 'exec'))
psql("create or replace function app_private.d9(t text) returns text language sql immutable as $$ select right(regexp_replace(coalesce(t,''),'\\D','','g'),9) $$;"
     "create or replace function app_private.student_pid() returns text language sql stable security definer as $$ select nullif(current_setting('t.pid',true),'') $$;")
psql(f=os.path.join(SQ, '2026-12-supporter-booking.sql')); psql(f=os.path.join(SQ, '2026-12-supporter-limits.sql'))
SC = {'def': {}, 'shax': {'s1': '', 'e1': '', 's2': '14:00', 'e2': '19:00'}, 'ziy': {'s1': '09:00', 'e1': '12:30', 's2': '', 'e2': ''}, 'erta': {'s1': '09:00', 'e1': '11:00', 's2': '14:00', 'e2': '16:00'},
      'kech': {'s1': '14:00', 'e1': '19:00', 's2': '', 'e2': ''}, 'q': {'s1': '10:40', 'e1': '13:00', 's2': '13:10', 'e2': '18:20'}}
SC = {k: {'days': [0, 1, 2, 3, 4, 5, 6], **v} for k, v in SC.items()}
def put(k, v): psql(f"insert into app_private.app_state_store(key,data,version) values('{k}',$j${json.dumps(v)}$j$::jsonb,1) on conflict(key) do update set data=excluded.data")
put('newActionAttendanceV2', {'schedules': SC}); put('newActionDirectorSettingsDemoV1', {'holidays': []}); put('newActionHolidaysV1', [])
put('newActionStaffRegistryV1', {'list': [{'id': k, 'name': k, 'role': 'Supporter', 'status': 'Faol', 'branch': 'F'} for k in SC]})
put('newActionDirectorSharedV1', {'people': [{'id': 'p1'}, {'id': 'p2'}], 'groups': [{'name': 'G', 'branch': 'F', 'direction': 'Ingliz tili', 'status': 'Faol'}], 'enrollments': [{'personId': p, 'group': 'G', 'status': 'Faol'} for p in ('p1', 'p2')]})
psql("delete from app_private.app_state_store where key='newActionSupBookingsV1'")
S = lambda k: json.loads(psql(f"select to_jsonb(app_private.sup_slots('{k}',current_date+1))"))
DEF = {'s1': '09:00', 'e1': '13:00', 's2': '14:00', 'e2': '18:00'}
js = json.loads(subprocess.check_output(['node', '-e', "global.window={};require(process.argv[1]);const S=JSON.parse(process.argv[2]),o={};for(const k in S)o[k]=window.SupBook.slotsFromSched(S[k]);console.log(JSON.stringify(o))", os.path.join(ROOT, 'supbook.js'), json.dumps({k: {**DEF, **v} for k, v in SC.items()})]))
ok('server va brauzer vaqtlari bir xil', all(S(k) == js[k] for k in SC), {k: (S(k), js[k]) for k in SC if S(k) != js[k]})
d = S('def'); ok('1-mahal oxirgi 12:00, 2-mahal oxirgi 17:30', max(x for x in d if x < '13') == '12:00' and d[-1] == '17:30' and S('shax')[-1] == '17:30' and S('ziy')[-1] == '12:00', d)
ok('ish vaqti ertaroq tugasa — o‘sha vaqtgacha', S('erta')[-1] == '15:30' and '10:30' in S('erta') and '11:00' not in S('erta') and S('kech')[-1] == '17:30')
def book(pid, sup, day, slots):
    rc, o, e = psql(f"select set_config('t.pid','{pid}',false); select 'OK' from (select public.student_sup_book('{sup}',to_char((now() at time zone 'Asia/Tashkent')::date+{day},'YYYY-MM-DD'),'{json.dumps(slots)}','Ism','G','M','')) z", check=False); return 'OK' if rc == 0 else e
ok('bitta vaqt — bo‘ladi', book('p1', 'shax', 1, ['14:00']) == 'OK', book('p2', 'shax', 1, ['14:30']))
ok('shu kuni ikkinchisi — yo‘q (boshqa supporterga ham)', all('allaqachon' in book('p1', s, 1, [t]) for s, t in [('shax', '15:00'), ('ziy', '09:00')]))
ok('birdan ikkita / bo‘sh — yo‘q', 'faqat bitta' in book('p1', 'shax', 2, ['14:00', '14:30']) and book('p1', 'shax', 2, []) != 'OK')
ok('chegaradan keyingi vaqt — yo‘q', all('ish vaqtiga' in book('p1', s, 2, [t]) for s, t in [('shax', '18:00'), ('def', '12:30')]))
ok('boshqa kunlar — bo‘ladi, 4 kundan ko‘p emas', [book('p1', 'shax', n, ['17:30']) for n in (2, 3, 4)] == ['OK'] * 3 and '4 kunga' in book('p1', 'shax', 5, ['14:00']))
ok('boshqa o‘quvchiga ta’sir qilmaydi, band vaqt band', book('p2', 'ziy', 2, ['12:00']) == 'OK' and 'band' in book('p2', 'shax', 3, ['17:30']))
psql("update app_private.app_state_store set data=jsonb_set(data,'{items}',(select jsonb_agg(x) from jsonb_array_elements(data->'items') x where not(x->>'pid'='p1' and x->>'time'='14:00'))) where key='newActionSupBookingsV1'")
ok('bekor qilgach shu kunga qayta yozilsa bo‘ladi', book('p1', 'shax', 1, ['16:00']) == 'OK')
psql(f=os.path.join(SQ, '2026-12-supporter-limits.rollback.sql')); ok('rollback', S('shax')[-1] == '18:30')
print(f'{OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
