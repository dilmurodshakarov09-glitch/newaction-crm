"""Haqiqiy SQL funksiyalari (tools/sql) ishlaydigan soxta bulut: vaqtinchalik lokal Postgres + brauzer panellari. Haqiqiy Supabase'ga ulanmaydi.
fake_cloud.Cloud bilan bir xil interfeys; har so'rov shu xodim nomidan (authenticated, JWT) bajariladi."""
import json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DBT = os.path.join(ROOT, 'tests', 'db')
DS = 'newActionDirectorSharedV1'
RPC = {'state_acl', 'staff_directory', 'state_put', 'state_del', 'ds_pull', 'ds_put'}


def start(port, data=None, staff=None, mig=True):
    """Lokal bazani production holatida tayyorlaydi; qaytadi: test yordamchilari (psql, sess, get, store, U …)."""
    f = os.path.join(DBT, 'role_scope_test.py')
    g = {'__file__': f, '__name__': 'pg_cloud_prelude'}
    exec(compile(open(f, encoding='utf8').read().split("DS='newActionDirectorSharedV1'\n")[0].replace("PORT='55461'", f"PORT='{port}'"), f, 'exec'), g)
    def psql(sql=None, f=None, check=True):  # uzun SQL buyruq qatoriga sig'maydi — stdin orqali
        p = subprocess.run(['psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1', '-At', '-f', f or '-'], input=None if f else sql, capture_output=True, text=True, env=g['ENV'])
        if check and p.returncode: raise RuntimeError(p.stderr[:600])
        return p.stdout.strip() if check else (p.returncode, p.stdout.strip(), p.stderr.strip())
    g['psql'] = psql; SQ, H = g['SQ'], g['H']
    psql(f=g['MG']); psql(f=os.path.join(H, 'save_load_prod.sql'))
    psql("create function public.student_state() returns jsonb language sql as 'select null::jsonb'; create function public.student_state_since(p_known jsonb) returns jsonb language sql as 'select null::jsonb'")
    psql(f=os.path.join(SQ, '2026-12-save-load.sql'))
    psql("create table app_private.daily_backups(id bigint generated always as identity, taken_at timestamptz default now(), kind text, key text, data jsonb, version bigint)")
    for u in (staff or {}).values(): psql(u)
    q = lambda o: '$j$' + json.dumps(o, ensure_ascii=False) + '$j$::jsonb'
    if data: psql('truncate app_private.app_state_store; insert into app_private.app_state_store(key,data,version) values ' + ','.join("('%s',%s,1)" % (k, q(v)) for k, v in data.items()))
    g['MIGF'], g['BACKF'] = os.path.join(SQ, '2026-12-ds-events.sql'), os.path.join(SQ, '2026-12-ds-events.rollback.sql')
    if mig: psql(f=g['MIGF'])
    g['q'] = q
    return g


class PgCloud:
    def __init__(self, g, reg, users):
        self.g, self.users = g, users  # users: sid -> U kaliti
        self.db = {'newActionStaffRegistryV1': {'data': reg}}
        self.log, self.fail, self.noDs = [], None, False

    def sql(self, who, s):
        rc, o, e = self.g['psql'](self.g['sess'](self.users[who['sid']]) + s, check=False)
        if rc:
            m = re.search(r'ERROR:\s+(.*)', e); t = m.group(1) if m else e
            return None, {'message': t, 'code': '40001' if t == 'conflict' else '42501' if 'Ruxsat' in t or 'permission denied' in t else 'P0001'}
        return o, None

    def rpc(self, who, name, a):
        if self.noDs and name in ('ds_pull', 'ds_put'): return {'error': {'message': 'Could not find the function public.' + name, 'code': 'PGRST202'}}
        if name.startswith(('inbox_', 'pay_card')):
            o, e = self.sql(who, f"select coalesce(to_jsonb(public.{name}({','.join(k + '=>' + ('null' if v is None else '$t$' + str(v) + '$t$') for k, v in a.items())}))::text,'null')")
            if self.fail:
                x = self.fail(who, name, a)
                if x: return {'error': x}
            return {'error': e} if e else {'data': json.loads(o or 'null')}
        if name not in RPC: return {'data': None}
        if self.fail:
            e = self.fail(who, name, a)
            if e: return {'error': e}
        num = ('p_version', 'p_known', 'p_n', 'p_c')
        args = ','.join(f"{k}=>" + (f"$t${v}$t$" if k == 'p_key' else 'null' if v is None else str(v) if k in num else self.g['q'](v)) for k, v in a.items())
        o, e = self.sql(who, f"select coalesce(to_jsonb(public.{name}({args}))::text,'null')" if name != 'state_del' else f'select public.state_del({args})')
        return {'error': e} if e else {'data': json.loads(o or 'null')}

    def handle(self, who, q):
        if q['op'] == 'rpc':
            r = self.rpc(who, q['name'], q.get('args') or {})
            self.log.append((who['sid'], q['name'], (q.get('args') or {}).get('p_key', ''), len(json.dumps(q, ensure_ascii=False)), len(json.dumps(r, ensure_ascii=False)), (r.get('error') or {}).get('code', '')))
            return r
        if q['table'] == 'profiles': return {'data': [who['profile']]}
        if q['table'] == 'app_state':
            w = ' where key in (' + ','.join(f"$t${k}$t$" for k in q['keys']) + ')' if q.get('keys') else ''
            full = 'data' in (q.get('cols') or '')
            o, e = self.sql(who, f"select coalesce(json_agg(json_build_object('key',key,{'' if not full else chr(39) + 'data' + chr(39) + ',data,'}'version',version))::text,'[]') from public.app_state{w}")
            self.log.append((who['sid'], 'select' + ('+data' if full else ''), ','.join(q.get('keys') or []), 0, len(o or ''), ''))
            return {'error': e} if e else {'data': json.loads(o)}
        return {'data': []}

    def route(self, who):
        return lambda r: r.fulfill(body=json.dumps(self.handle(who, json.loads(r.request.post_data)), ensure_ascii=False), content_type='application/json')
