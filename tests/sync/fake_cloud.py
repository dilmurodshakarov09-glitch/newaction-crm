"""Bir nechta panel ulanadigan umumiy soxta bulut (haqiqiy Supabase'ga ulanmaydi).
Haqiqiy serverdagidek: jsonb maydonlar tartibini o'zgartiradi, versiyani tekshiradi, filial xodimiga boshqa filial balans nusxasi berilmaydi."""
import json

DS, LEDGER, PUB = 'newActionDirectorSharedV1', 'newActionStudentLedgerV1', 'newActionStaffRatingPubV1'


def jsonb(x):
    """jsonb: kalitlar avval uzunligi, keyin baytlari bo'yicha tartiblanadi."""
    if isinstance(x, dict):
        return {k: jsonb(x[k]) for k in sorted(x, key=lambda k: (len(k.encode()), k.encode()))}
    if isinstance(x, list):
        return [jsonb(v) for v in x]
    return x


class Cloud:
    def __init__(self, db, server_noop=False):
        self.db = {k: {'data': jsonb(v), 'version': 1} for k, v in db.items()}
        self.puts, self.conflicts, self.writes, self.reads, self.fail = [], {}, {}, {}, None
        self.server_noop = server_noop

    def own(self, who):
        d = self.db[DS]['data']
        gs = {g['name'] for g in d['groups'] if g['branch'] == who['branch']}
        return {str(e['personId']) for e in d['enrollments'] if e['group'] in gs}

    def view(self, who, k):
        d = self.db[k]['data']
        if who['role'] != 'super_admin' and k == LEDGER:
            o = self.own(who)
            d = {**d, 'by': {p: v for p, v in d.get('by', {}).items() if p in o}}
        return d

    def merge(self, who, k, new):
        if who['role'] != 'super_admin' and k == LEDGER:
            o, cur = self.own(who), (self.db.get(k) or {'data': {}})['data']
            by = {p: v for p, v in cur.get('by', {}).items() if p not in o}
            by.update({p: v for p, v in new.get('by', {}).items() if p in o})
            return {**new, 'by': by}
        return new

    def rpc(self, who, name, a):
        if name == 'state_acl':
            return {'data': {'all': True, 'rw': [], 'deny': [], 'prefix_rw': []}}
        if name == 'state_put':
            k, r = a['p_key'], self.db.get(a['p_key'])
            if self.fail:
                e = self.fail(who, k)
                if e:
                    return {'error': e}
            self.puts.append((who['sid'], k))
            if (r['version'] if r else 0) != a['p_version']:
                self.conflicts[k] = self.conflicts.get(k, 0) + 1
                return {'error': {'message': 'conflict', 'code': '40001'}}
            nd = jsonb(self.merge(who, k, a['p_data']))
            if r and nd == r['data']:
                return {'data': r['version']}
            self.db[k] = {'data': nd, 'version': (r['version'] if r else 0) + 1}
            self.writes[k] = self.writes.get(k, 0) + 1
            return {'data': self.db[k]['version']}
        return {'data': None}

    def handle(self, who, q):
        if q['op'] == 'rpc':
            return self.rpc(who, q['name'], q.get('args') or {})
        if q['table'] == 'profiles':
            return {'data': [who['profile']]}
        if q['table'] == 'app_state':
            ks = [k for k in self.db if not q.get('keys') or k in q['keys']]
            if 'data' in (q.get('cols') or ''):
                for k in ks:
                    self.reads[k] = self.reads.get(k, 0) + 1
                return {'data': [{'key': k, 'data': self.view(who, k), 'version': self.db[k]['version']} for k in ks]}
            return {'data': [{'key': k, 'version': self.db[k]['version']} for k in ks]}
        return {'data': []}

    def route(self, who):
        def h(r):
            r.fulfill(body=json.dumps(self.handle(who, json.loads(r.request.post_data)), ensure_ascii=False), content_type='application/json')
        return h


CLIENT = r"""(()=>{const net=q=>fetch('http://127.0.0.1:%PORT%/__cloud',{method:'POST',body:JSON.stringify(q)}).then(r=>r.json()).then(r=>({data:r.data===undefined?null:r.data,error:r.error||null}),e=>({data:null,error:{message:String(e&&e.message||e)}}));
 const ok=d=>Promise.resolve({data:d,error:null}),U={id:'%UID%'};
 const from=t=>{let keys=null,cols='';const go=()=>net({op:'from',table:t,keys,cols});
  const o={select:c=>{cols=String(c||'');return o},order:()=>o,limit:()=>o,eq:(a,v)=>{if(a==='key')keys=[v];return o},in:(a,v)=>{keys=v;return o},maybeSingle:()=>go().then(r=>({data:r.data&&r.data[0]||null,error:r.error})),single:()=>o.maybeSingle(),then:(a,b)=>go().then(a,b)};return o};
 window.supabase={createClient:()=>({from,auth:{getSession:()=>ok({session:{user:U,access_token:'t'}}),getUser:()=>ok({user:U}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}}),signOut:()=>ok(null)},
  rpc:(name,args)=>net({op:'rpc',name,args}),functions:{invoke:()=>ok({})},channel:()=>({on(){return this},subscribe(){return this}}),removeChannel(){}})}})();"""


def open_panel(br, cloud, port, panel, sid, role, branch, fast=10, extra=None, size=None):
    """fast — 10 s va undan uzun setInterval'lar shuncha marta tezlashadi (15 s kutish testda 1,5 s)."""
    who = {'sid': sid, 'role': role, 'branch': branch, 'profile': {'id': 'u-' + sid, 'full_name': sid, 'phone': '+998900000001', 'role': role, 'branch_id': 'b', 'active': True}}
    ctx = br.new_context(viewport=size or {'width': 1500, 'height': 1000})
    pg = ctx.new_page()
    pg.errs, pg.who = [], who
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    js = CLIENT.replace('%PORT%', str(port)).replace('%UID%', 'u-' + sid)
    pg.route(lambda u: not u.startswith('http://127.0.0.1'), lambda r: r.fulfill(body=js, content_type='text/javascript') if 'supabase' in r.request.url else r.abort())
    pg.route('**/__cloud', cloud.route(who))
    seed = {'newActionDemoOffV1': '1', 'newActionStaffRegistryV1': cloud.db['newActionStaffRegistryV1']['data'], 'newActionAuthSessionV1': {'staffId': sid, 'v': 1, 'at': 1},
            'newActionCloudUserV1': {'name': sid, 'role': role}, 'newActionCloudAuthV1': {'access_token': 't', 'user': {'id': 'u-' + sid}}, 'newActionSyncRecoverV1': '1'}
    seed.update(extra or {})
    pg.add_init_script("(()=>{const s=%s,F=%d;const si=window.setInterval;window.setInterval=(f,t,...a)=>si(f,t>=10000?t/F:t,...a);if(!sessionStorage.getItem('__s')){for(const k in s)localStorage.setItem(k,typeof s[k]==='string'?s[k]:JSON.stringify(s[k]));sessionStorage.setItem('__s','1')}"
                       "for(const k of ['newActionAuthSessionV1'])sessionStorage.setItem(k,JSON.stringify(s[k]))})()" % (json.dumps(seed), fast))
    pg.goto(f'http://127.0.0.1:{port}/{panel}.html')
    pg.wait_for_function("()=>window.NASync&&NASync.status&&['saved','saving'].includes(NASync.status())", timeout=20000)
    return pg
