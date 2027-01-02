"""21-mikrorayon menejeri marketing xodimlarini tahrirlaydi (tools/sql/2027-01-mk-manager-staff.sql). Lokal Postgres + haqiqiy panel; Supabase'ga ulanmaydi.
Ishga tushirish: python3 tests/db/mk_manager_staff_test.py
Dilmurod (2027-01-02): «oyligi faqat ko'rish; Davomat bo'limida ularning ish davomati; tahrirlash va parol qo'yish. Qo'shish va o'chirish ochilmaydi.
26-mikrorayon menejeri va administratorlarda hech narsa o'zgarmaydi».
 1) oldin menejer tahriri bazada jim qaytariladi; 2) keyin faqat ism/telefon/tug'ilgan kun/parol; lavozim, rol, filial, holat — yo'q;
 3) qo'shish, o'chirish yo'q; 4) boshqa hamma — aynan avvalgidek; 5) panel: tahrir, parol (aloqa uzilsa ham yo'qolmaydi), davomat; 6) rollback."""
import json, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tests', 'sync'))
from playwright.sync_api import sync_playwright
import fake_cloud
from pg_cloud import start, PgCloud, DS
PORT, fails = int(os.environ.get('PORT_', 8899)), []


def ck(n, c, x=''):
    print(('OK   ' if c else 'FAIL ') + n, '' if c else str(x)[:900], flush=True)
    if not c: fails.append(n)


K, ATT, PAY, RM = 'newActionStaffRegistryV1', 'newActionAttendanceV2', 'newActionPayrollDemoV1', 'newActionEmployeeRoadmapDemoV1'
B26, B21 = '26-mikrorayon', '21-mikrorayon'
st = lambda i, n, r, b, ph, s='Faol', p=None, **o: {'id': i, 'name': n, 'role': r, 'position': p or r, 'phone': ph, 'branch': b, 'status': s, 'v': 1, 'birth': '2000-01-01', 'pin': None, **o}
REG = {'history': [{'at': '1', 'actor': 'Direktor', 'branch': 'Markaz', 'text': 'Mob One qo‘shildi'}], 'list': [
    st('dddddddd', 'Dir', 'Direktor', 'Markaz', '+998 90 777 77 77'), st('ffffffff', 'Mgr', 'Filial menejeri', B26, '+998 90 666 66 66'), st('eeeeeeee', 'Jon', 'Filial menejeri', B21, '+998 90 888 88 88'),
    st('aaaaaaaa', 'Ali Teacher', 'O‘qituvchi', B26, '+998 90 111 11 11', pin='111111'), st('bbbbbbbb', 'Vali Teacher', 'O‘qituvchi', B21, '+998 90 222 22 22', pin='222222'),
    st('a1a1a1a1', 'Adm Bir', 'Administrator', B21, '+998 90 909 09 09'),
    st('m0000001', 'Mob One', 'Marketing xodimi', 'Markaz', '+998 90 555 55 55', p='Mobilograf'), st('m0000002', 'Yuz Ikki', 'Marketing xodimi', 'Markaz', '+998 90 555 55 56', p='Brandface', pin='987654'),
    st('m0000003', 'Eski Uch', 'Marketing xodimi', 'Markaz', '+998 90 555 55 57', 'O‘chirilgan', 'Mobilograf', pin='345678')]}
D = {DS: {'groups': [], 'people': [], 'enrollments': [], 'events': []}, K: REG, 'newActionDemoOffV1': 1, ATT: {'records': {'m0000001|2026-12-30': {'in1': '09:00', 'out1': '13:00'}}, 'schedules': {}, 'history': [], 'seed': 2},
     PAY: {'staff': {'Mobilograf': {'fixed': 4000000}, 'Brandface': {'fixed': 3000000}}, 'approvals': []}, RM: {'assignments': {'marketing|Mobilograf': {'fix': 4000000}}, 'tasks': [], 'rm2Seeded': 1}}
G = start('55491', D, staff={}); psql, get, put, U = G['psql'], G['get'], G['put'], G['U']
SQ = os.path.join(ROOT, 'tools', 'sql'); psql(f=os.path.join(SQ, '2026-12-teacher-pay.sql'))
MIG, RB = os.path.join(SQ, '2027-01-mk-manager-staff.sql'), os.path.join(SQ, '2027-01-mk-manager-staff.rollback.sql')
U['m21'], U['adm21'], U['ba21'] = ('99999999-0000-0000-0000-0000000000b%d' % i for i in (1, 2, 3))
psql(f"insert into public.profiles(id,role,branch_id,full_name,phone) values('{U['m21']}','manager','{G['B21']}','Jon','+998908888888'),('{U['adm21']}','admin','{G['B21']}','Adm Bir','+998909090909'),('{U['ba21']}','branch_admin','{G['B21']}','Ba Bir','+998909090910')")
FN = "select string_agg(p.oid::regprocedure::text||'='||md5(pg_get_functiondef(p.oid))||'='||coalesce(array(select unnest(p.proacl)::text order by 1)::text,'null'),E'\\n' order by p.oid::regprocedure::text) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in ('app_private','public') and p.prokind='f'"
PROD = {'state_view': 'fd71af80ee3baec7c28384cb823656bb', 'state_merge': '005d09d9602176ef38044d6254a7df69', 'st_ctx': 'e8e495832a26e6b0e5c50e455020302d', 'st_brarr_merge': '27eb641a1910bd43e8a32ad1e97df42b'}  # 2027-01-02 da production'dagi md5(prosrc)
md = lambda: {k: psql(f"select md5(p.prosrc) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname='app_private' and p.proname='{k}'") for k in PROD}
dbv = lambda k=K: json.loads(psql(f"select data::text from app_private.app_state_store where key='{k}'"))
ver = lambda k=K: int(psql(f"select version from app_private.app_state_store where key='{k}'"))
row = lambda i: next((x for x in dbv()['list'] if x['id'] == i), None)
reset = lambda: psql(f"update app_private.app_state_store set data={G['q'](REG)} where key='{K}'")


def edit(w, i, p=None, drop=(), add=None, gone=False):
    """Xodim panelidagidek: o'qiydi, o'zgartiradi, butun ro'yxatni qaytarib yuboradi."""
    v = get(w, K)
    for x in v['list']:
        if x['id'] == i:
            x.update(p or {}); [x.pop(d, None) for d in drop]
    if gone: v['list'] = [x for x in v['list'] if x['id'] != i]
    if add: v['list'].append(add)
    return put(w, K, v)


can = lambda w, ph: psql(G['sess'](w) + f"select public.mk_staff_can('{ph}')::text", check=False)
OTH = ['mgr', 'adm21', 'ba21', 'teacher', 'sup', 'mk', 'dir']
NEW = {'name': 'Mob Yangi', 'phone': '+998 90 555 55 99', 'birth': '2001-02-03', 'pin': '654321', 'v': 2}


class Cl(PgCloud):
    """Edge funksiya chaqirig'ini yozib boradi (create-staff alohida testda: tests/staff/create_staff_edge_test.mjs)."""
    def __init__(self, *a): super().__init__(*a); self.fn, self.fnErr = [], None
    def handle(self, who, q):
        if q['op'] == 'fn':
            self.fn.append((q['name'], q['body'])); return {'error': self.fnErr} if self.fnErr else {'data': {'message': 'Hisob yangilandi.'}}
        return super().handle(who, q)


fake_cloud.CLIENT = fake_cloud.CLIENT.replace("functions:{invoke:()=>ok({})}", "functions:{invoke:(n,o)=>net({op:'fn',name:n,body:o&&o.body}).then(r=>r.error?{data:null,error:{name:'FunctionsFetchError',message:'x',context:r.error.code?{status:+r.error.code,json:()=>Promise.resolve({error:r.error.message})}:{}}}:r)}")
CL = Cl(G, REG, {'eeeeeeee': 'm21', 'ffffffff': 'mgr', 'dddddddd': 'dir'})
srv = subprocess.Popen(['python3', '-m', 'http.server', str(PORT), '--bind', '127.0.0.1', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
panel = lambda br, sid, role, b, pg='manager': fake_cloud.open_panel(br, CL, PORT, pg, sid, role, b, extra={'newActionCloudUserV1': {'name': sid, 'role': role, 'phone': next(x['phone'] for x in REG['list'] if x['id'] == sid)}})


def until(f, s=12):  # brauzer so'rovlariga javob berilishi uchun sahifa orqali kutiladi
    t = time.time()
    while time.time() - t < s:
        v = f()
        if v: return v
        q.wait_for_timeout(300)
    return f()


try:
    print('--- Oldin'); base = psql(FN)
    ck('sinov bazasi = production funksiyalari (md5)', md() == PROD, md())
    edit('m21', 'm0000001', NEW); ck('oldin: menejer tahriri bazada jim qaytariladi (muammo takrorlanadi)', row('m0000001') == REG['list'][6], row('m0000001'))
    was = {w: {k: get(w, k) for k in D if k != DS} for w in OTH}
    print('--- Migratsiya'); psql(f=MIG); one = psql(FN); psql(f=MIG); ck('ikki marta qo‘yish xavfsiz', psql(FN) == one)
    ck('boshqalarga ko‘rinadigan ma’lumot aynan avvalgidek', all({k: get(w, k) for k in D if k != DS} == was[w] for w in OTH), [w for w in OTH if {k: get(w, k) for k in D if k != DS} != was[w]])
    v = {x['id']: x for x in get('m21', K)['list']}
    ck('21 menejer: faol marketing xodimining hali yuborilmagan paroli saqlanadi, o‘chirilganiniki va 26-filialniki yo‘q', v['m0000002'].get('pin') == '987654' and 'pin' not in v['m0000003'] and 'aaaaaaaa' not in v, v)
    r = edit('m21', 'm0000001', NEW); ck('21 menejer: ism, telefon, tug‘ilgan kun, parol saqlanadi', r[0] and row('m0000001') == {**REG['list'][6], **NEW}, [r, row('m0000001')])
    edit('m21', 'm0000001', {'role': 'Direktor', 'position': 'Brandface', 'branch': B21, 'status': 'O‘chirilgan', 'fixed': 9, 'v': 3}); x = row('m0000001')
    ck('rol, lavozim, filial, holat va begona maydon o‘zgarmaydi', {k: x.get(k) for k in ('role', 'position', 'branch', 'status', 'fixed')} == {'role': 'Marketing xodimi', 'position': 'Mobilograf', 'branch': 'Markaz', 'status': 'Faol', 'fixed': None}, x)
    edit('m21', 'm0000001', drop=('pin', 'birth')); x = row('m0000001'); ck('yuborilmagan maydon (eski sahifa) bazadagidek qoladi', x.get('pin') == '654321' and x['birth'] == '2001-02-03', x)
    edit('m21', 'm0000001', {'pin': None}); ck('parol bulutga yuborilgach reestrdan o‘chadi', row('m0000001')['pin'] is None)
    for bad in ({'name': ''}, {'name': 5}, {'name': None}, {'phone': '12'}, {'phone': None}, {'v': 'x'}): edit('m21', 'm0000001', bad)
    x = row('m0000001'); ck('noto‘g‘ri ism/telefon qabul qilinmaydi', x['name'] == 'Mob Yangi' and x['phone'] == NEW['phone'] and isinstance(x['v'], int), x)
    n = len(dbv()['list']); edit('m21', 'm0000001', gone=True); ck('ro‘yxatdan olib tashlay olmaydi', row('m0000001') is not None and len(dbv()['list']) == n, [n, [x['id'] for x in dbv()['list']]])
    edit('m21', None, add=st('m0000009', 'Yangi Marketolog', 'Marketing xodimi', 'Markaz', '+998 90 123 45 67', p='Mobilograf')); ck('marketing xodimi qo‘sha olmaydi', row('m0000009') is None and len(dbv()['list']) == n, [n, [x['id'] for x in dbv()['list']]])
    edit('m21', 'm0000003', {'name': 'Tirildi', 'status': 'Faol', 'pin': '1'}); ck('o‘chirilgan marketing xodimiga tegmaydi', row('m0000003') == REG['list'][8], row('m0000003'))
    edit('m21', 'dddddddd', {'name': 'Soxta', 'phone': '+998 90 000 00 00', 'pin': '1'}); ck('Markazdagi direktor yozuviga tegmaydi', row('dddddddd') == REG['list'][0], row('dddddddd'))
    edit('m21', 'dddddddd', {'name': 'Soxta', 'branch': B21}); ck('filialini o‘zinikiga almashtirib ham tegolmaydi', row('dddddddd') == REG['list'][0], row('dddddddd'))
    edit('m21', 'bbbbbbbb', {'name': 'Vali Yangi'}); ck('o‘z filiali xodimi avvalgidek', row('bbbbbbbb')['name'] == 'Vali Yangi' and row('bbbbbbbb')['pin'] == '222222')
    edit('m21', 'bbbbbbbb', {'role': 'Marketing xodimi', 'branch': 'Markaz'}); x = row('bbbbbbbb'); ck('o‘z xodimini «Markaz»ga (marketingga) o‘tkaza olmaydi', x['branch'] == B21, x)
    for w in ('mgr', 'adm21', 'ba21'):
        reset(); edit(w, 'm0000001', NEW); edit(w, 'm0000002', {'pin': '000000'}); edit(w, 'm0000001', {**NEW, 'branch': B26 if w == 'mgr' else B21}); edit(w, 'dddddddd', {'name': 'Soxta', 'branch': B26 if w == 'mgr' else B21}); edit(w, 'm0000002', gone=True); edit(w, None, add=st('m0000009', 'Yangi', 'Marketing xodimi', 'Markaz', '+998 90 123 45 67')); ck(f'{w}: marketing xodimini o‘zgartira olmaydi', dbv()['list'] == REG['list'], [row('m0000001'), row('m0000002')])
    reset(); edit('mgr', 'aaaaaaaa', {'name': 'Ali Besh', 'status': 'O‘chirilgan'}); edit('mgr', None, add=st('n0000001', 'Yangi Ustoz', 'O‘qituvchi', B26, '+998 90 321 00 00', pin='111222')); x = dbv()['list']
    ck('26 menejer: o‘z xodimini tahrirlash, o‘chirish, qo‘shish avvalgidek, tartib saqlanadi', [y['id'] for y in x] == [y['id'] for y in REG['list']] + ['n0000001'] and row('aaaaaaaa')['status'] == 'O‘chirilgan' and row('aaaaaaaa')['pin'] == '111111' and x[-1]['pin'] == '111222' and [y for y in x if y['branch'] == 'Markaz'] == [y for y in REG['list'] if y['branch'] == 'Markaz'], x)
    reset(); edit('dir', 'm0000001', {'position': 'Grafik dizayner'}); ck('direktor avvalgidek hammasini o‘zgartiradi', row('m0000001')['position'] == 'Grafik dizayner'); reset()
    print('--- mk_staff_can'); J = lambda w, ph: json.loads(can(w, ph)[1] or 'null')
    ck('21 menejer: faol marketing xodimi telefoni (har xil yozuvda)', J('m21', '+998905555555') == J('m21', '90 555-55-55') == {'found': True, 'position': 'Mobilograf'}, can('m21', '+998905555555'))
    ck('21 menejer: o‘chirilgan, boshqa lavozim, yo‘q yoki bo‘sh telefon', all(J('m21', p)['found'] is False for p in ('+998905555557', '+998902222222', '+998907777777', '+998900000000', '', '5555')), [can('m21', p) for p in ('+998905555557', '', '5555')])
    ck('boshqalar (direktor ham) null oladi', all(J(w, '+998905555555') is None for w in OTH), [can(w, '+998905555555') for w in OTH])
    ck('kirmagan odam va ichki funksiyalar yopiq', psql("set role anon; select public.mk_staff_can('1')", check=False)[0] != 0 and psql(G['sess']('m21') + "select app_private.st_mk_staff('{}'::jsonb,'{}'::jsonb)", check=False)[0] != 0 and psql(G['sess']('m21') + "select app_private.st_mk_reg_merge('{}'::jsonb,'{}'::jsonb,'{}'::jsonb,'{}'::jsonb)", check=False)[0] != 0)
    print('--- Panel (haqiqiy SQL bilan)')
    with sync_playwright() as pw:
        br = pw.chromium.launch(); q = panel(br, 'eeeeeeee', 'manager', B21); q.evaluate("()=>document.querySelector('nav [data-manager-view=staff]').click()"); q.wait_for_timeout(600)
        q.click('#st-body [data-st-edit=m0000001]'); q.fill('dialog[open] [name=name]', 'Mob Panel'); q.fill('dialog[open] [name=birth]', '1999-09-09'); q.click('dialog[open] footer .primary')
        ck('panel: tahrir bazaga yetdi va qaytib ketmadi', until(lambda: row('m0000001')['name'] == 'Mob Panel') and row('m0000001')['birth'] == '1999-09-09' and row('m0000001')['position'] == 'Mobilograf' and row('m0000001')['branch'] == 'Markaz', row('m0000001'))
        ck('panel: create-staff chaqirildi (rol marketing, filialsiz)', CL.fn and CL.fn[-1][0] == 'create-staff' and CL.fn[-1][1]['role'] == 'marketing' and CL.fn[-1][1]['branchName'] is None and CL.fn[-1][1]['position'] == 'Mobilograf', CL.fn)
        # server hisobni hali saqlay olmadi (aloqa/409) — parol yo'qolmasin: boshqa kompyuterda ro'yxat o'zgarsa ham
        CL.fnErr = {'code': '409', 'message': 'hali yo‘q'}; q.click('#st-body [data-st-pw=m0000001]'); q.fill('dialog[open] [name=pin]', '246810'); q.click('dialog[open] footer .primary')
        ck('parol: bulut hisobi saqlanmaguncha navbatda', until(lambda: row('m0000001')['pin'] == '246810') and q.evaluate("()=>localStorage.getItem('newActionCloudStaffPendingV1')") == '["m0000001"]', row('m0000001'))
        o = dbv(); next(x for x in o['list'] if x['id'] == 'aaaaaaaa')['name'] = 'Ali Ikki'; next(x for x in o['list'] if x['id'] == 'bbbbbbbb')['name'] = 'Vali Uch'; psql(f"update app_private.app_state_store set data={G['q'](o)}, version=version+1 where key='{K}'")
        loc = "()=>(JSON.parse(localStorage.getItem('newActionStaffRegistryV1')).list.find(x=>x.id==='m0000001')||{}).pin"
        until(lambda: q.evaluate("()=>JSON.parse(localStorage.getItem('newActionStaffRegistryV1')).list.find(x=>x.id==='bbbbbbbb').name") == 'Vali Uch', 20)
        ck('parol: ro‘yxat boshqa kompyuterda o‘zgarsa ham brauzerda ham, bazada ham turibdi', q.evaluate(loc) == '246810' and row('m0000001')['pin'] == '246810', [q.evaluate(loc), row('m0000001')])
        CL.fnErr = None; m = len(CL.fn); ok = until(lambda: any(b['phone'] == REG['list'][6]['phone'] and b['password'] == '246810' for _, b in CL.fn[m:]), 20); ck('parol: aloqa tiklangach o‘zi yuborildi', ok, CL.fn[m:])
        ck('parol: yuborilgach ochiq holda qolmaydi', until(lambda: row('m0000001')['pin'] is None) and q.evaluate("()=>localStorage.getItem('newActionCloudStaffPendingV1')") is None, row('m0000001'))
        # davomat
        q.evaluate("()=>showDirectorView('attendance')"); q.wait_for_timeout(500); q.click('#at-body [data-at-edit=m0000001]'); q.fill('dialog[open] [name=in1]', '09:05'); q.fill('dialog[open] [name=reason]', 'Sinov'); q.click('dialog[open] footer .primary')
        ck('davomat: menejer kiritgan vaqt bazada', until(lambda: [v for k, v in dbv(ATT)['records'].items() if k.startswith('m0000001|') and v.get('in1') == '09:05']), dbv(ATT))
        ck('panel: saqlash xatosi va JS xato yo‘q', q.errs == [] and q.evaluate("NASync.status()") == 'saved', [q.errs, q.evaluate("NASync.status()")]); q.context.close()
        print('--- Rollback'); psql(f=RB); ck('rollback: hamma funksiya va ruxsatlar aynan avvalgidek', psql(FN) == base and md() == PROD, [x for x in psql(FN).split('\n') if x not in base.split('\n')])
        q = panel(br, 'eeeeeeee', 'manager', B21); q.evaluate("()=>document.querySelector('nav [data-manager-view=staff]').click()"); q.wait_for_timeout(500); ck('rollbackdan keyin ham sahifa ochiladi', q.locator('#st-body tr').count() >= 4 and q.errs == [], q.errs); br.close()
finally:
    srv.terminate()
print('\nNATIJA:', 'HAMMASI OK' if not fails else f'{len(fails)} ta FAIL: {fails}'); sys.exit(1 if fails else 0)
