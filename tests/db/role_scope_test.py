#!/usr/bin/env python3
"""Rollar chegarasi (tools/sql/2026-12-role-scope.sql) testi: vaqtinchalik lokal Postgres, soxta ma'lumot.
Ishga tushirish: python3 tests/db/role_scope_test.py"""
import json, os, subprocess, sys, tempfile, glob, shutil, atexit
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..')); H=os.path.join(R,'tests/db'); SQ=os.path.join(R,'tools/sql')
bins=sorted(glob.glob('/usr/lib/postgresql/*/bin'))
if not bins: print("postgres topilmadi — o'tkazib yuborildi"); sys.exit(0)
PGB=bins[-1]; PORT='55461'
T=tempfile.mkdtemp(prefix='na-rstest.',dir='/tmp'); os.chmod(T,0o755); root=os.getuid()==0
if root: shutil.chown(T,'postgres')
def sh(cmd): return subprocess.run(['su','postgres','-c',cmd] if root else ['bash','-c',cmd],capture_output=True,text=True)
sh(f"{PGB}/initdb -D {T}/data -A trust -U postgres"); r=sh(f"{PGB}/pg_ctl -D {T}/data -o '-p {PORT} -k {T} -c listen_addresses=' -l {T}/log.txt start")
def stop(): sh(f"{PGB}/pg_ctl -D {T}/data stop -m fast"); shutil.rmtree(T,ignore_errors=True)
atexit.register(stop)
ENV=dict(os.environ,PGHOST=T,PGPORT=PORT,PGUSER='postgres',PGDATABASE='postgres',PGOPTIONS='-c client_min_messages=warning')
def psql(sql=None,f=None,check=True):
    a=['psql','-X','-q','-v','ON_ERROR_STOP=1','-At']+(['-f',f] if f else ['-c',sql])
    p=subprocess.run(a,capture_output=True,text=True,env=ENV)
    if check and p.returncode: raise RuntimeError(p.stderr[:600])
    return p.stdout.strip() if check else (p.returncode,p.stdout.strip(),p.stderr.strip())
OKN=[0,0]
def ok(name,cond,info=''):
    OKN[0 if cond else 1]+=1; print(('  OK   ' if cond else '  FAIL ')+name+('' if cond else f' ({str(info)[:300]})'))
# --- baza: stublar + repo migratsiyalari + production farqlari + rollback fayli = production holati
psql(f=os.path.join(H,'role_scope_setup.sql'))
for f in ['app-state-branch-scope','content-item-merge','teacher-id-link','teacher-rating-pub','rating-board','rating-stamp','turbo','exam-rating']: psql(f=os.path.join(SQ,f'2026-12-{f}.sql'))
psql(f=os.path.join(H,'role_scope_prod.sql'))
RB=os.path.join(SQ,'2026-12-role-scope.rollback.sql'); MG=os.path.join(SQ,'2026-12-role-scope.sql')
psql(f=RB)
FN="select md5(string_agg(p.prosrc,'|' order by n.nspname,p.proname,pg_get_function_identity_arguments(p.oid))) from pg_proc p join pg_namespace n on n.oid=p.pronamespace where (n.nspname='app_private' or p.proname in ('state_del','state_put','state_acl')) and p.proname not like 'st\\_rs\\_%'"
BASE=psql(FN)
# production'dagi (2026-12-22) funksiyalar: rollback fayli aynan shularni qaytarishi kerak
PROD={'app_private.office_for':'d713ddfd59adb074d23b458ae102f9da','app_private.st_ctx':'ffe19c6dbb9a92c105ef9a2fe149d14f','app_private.staff_for':'94516f5dd950399135ddfdeb5bb584b6','app_private.state_acl_json':'cac9ea2d7bd986d38f58cbc3d84604ac','app_private.state_can':'77e01e398e349be0ef9ef5c2c0238820','app_private.state_merge':'cf9f725ed19869c3c5c80ffda53d922a','app_private.state_view':'7f30a3e4b16f9b56a9e11b98af1e96dd','public.rating_board':'a236d448f729fd40bb81e861e00794d6','public.rating_stamp':'6d33e82effa4089e5ace570cf79a848d','public.staff_directory':'7176b79ca52e9ef2273fec47dc7b6cff','public.state_del':'437efd497b6430779f6fff682d2c4db1'}
def prodmd5(): return {k:v for k,v in (x.split('=') for x in psql("select string_agg(n.nspname||'.'||p.proname||'='||md5(p.prosrc),',') from pg_proc p join pg_namespace n on n.oid=p.pronamespace where n.nspname in('public','app_private')").split(',')) if k in PROD}
# --- soxta ma'lumot
U=dict(teacher='11111111-1111-1111-1111-111111111111',sup='22222222-2222-2222-2222-222222222222',mk='33333333-3333-3333-3333-333333333333',mgr='44444444-4444-4444-4444-444444444444',dir='55555555-5555-5555-5555-555555555555',t2='66666666-6666-6666-6666-666666666666',nobr='77777777-7777-7777-7777-777777777777')
B26='a0000000-0000-0000-0000-000000000026'; B21='a0000000-0000-0000-0000-000000000021'
D={
'newActionStaffRegistryV1':{'list':[
  {'id':'aaaaaaaa','name':'Ali Teacher','role':'O‘qituvchi','phone':'+998901111111','branch':'26-mikrorayon','status':'Faol','pin':'111111'},
  {'id':'bbbbbbbb','name':'Vali Teacher','role':'O‘qituvchi','phone':'+998902222222','branch':'21-mikrorayon','status':'Faol','pin':'222222'},
  {'id':'cccccccc','name':'Sup One','role':'Supporter','phone':'+998903333333','branch':'26-mikrorayon','status':'Faol','pin':'333333'},
  {'id':'dddddddd','name':'Sup Two','role':'Supporter','phone':'+998904444444','branch':'21-mikrorayon','status':'Faol','pin':'444444'}],'history':[]},
'newActionDirectorSharedV1':{'migs':{'x':1},'marketingShares':{'s':5},
  'groups':[{'name':'G1','branch':'26-mikrorayon','teacher':'Ali Teacher','teacherId':'aaaaaaaa','course':'Beginner','price':500000,'module':'3-1','exams':[]},
            {'name':'G2','branch':'21-mikrorayon','teacher':'Vali Teacher','teacherId':'bbbbbbbb','course':'Rus tili','price':400000},
            {'name':'G3','branch':'26-mikrorayon','teacher':'Vali Teacher','teacherId':'bbbbbbbb','course':'Kids','price':300000}],
  'people':[{'id':'p1','name':'Aziz','phone':'+998911','pin':'1234','note':'qarzi bor','source':'Instagram'},{'id':'p2','name':'Bek','phone':'+998912','pin':'2345'},{'id':'p3','name':'Dil','phone':'+998913','pin':'3456'}],
  'enrollments':[{'id':'e1','personId':'p1','group':'G1','status':'Faol','balance':-100000,'payPromise':'2026-12-30','marks':{'2026-12-01':'present'},'points':5},
                 {'id':'e2','personId':'p2','group':'G2','status':'Faol','balance':0,'marks':{'2026-12-01':'absent'}},
                 {'id':'e3','personId':'p3','group':'G3','status':'Faol','balance':50000}],
  'events':[{'id':'v1','type':'attendance','group':'G1','date':'2026-12-01'},{'id':'v2','type':'payment','group':'G1','personId':'p1','amount':1},{'id':'v3','type':'attendance','group':'G2'},{'id':'v4','type':'person-edit','personId':'p2'},{'id':'v5','type':'group-module','group':'G3','topic':'1B'}]},
'newActionStudentAppV1':{'u':{'p1':{'attempts':[{'group':'G1'}]},'p2':{'attempts':[{'group':'G2'}]},'p3':{'attempts':[]}}},
'newActionKidsV1':{'daily':{'p1':{'2026-12-01':10},'p2':{'2026-12-01':20},'p3':{'2026-12-01':30}},'grades':[]},
'newActionStudentWorksV1':{'v10':1,'items':[{'id':'w1','group':'G1','studentId':'p1','score':None},{'id':'w2','group':'G2','studentId':'p2'}]},
'newActionStudentOutcomesV1':{'finalExams':[{'examId':'x1','studentId':'p1','group':'G1','score':70,'attempt':1},{'examId':'x2','studentId':'p2','group':'G2','score':60}],'examRating':[{'examId':'x1','studentId':'p1','group':'G1','pts':30},{'examId':'x2','studentId':'p2','group':'G2','pts':20}]},
'newActionNoticesV1':{'items':[{'id':'n1','group':'G1','teacher':'Ali Teacher','text':'a'},{'id':'n2','group':'G2','teacher':'Vali Teacher','text':'b'}]},
'newActionAttendanceV2':{'seed':2,'records':{'aaaaaaaa|2026-12-01':{'in':'09:00'},'bbbbbbbb|2026-12-01':{'in':'10:00'},'cccccccc|2026-12-01':{'in':'11:00'}},'schedules':{'aaaaaaaa':{'days':[1]},'bbbbbbbb':{'days':[2]},'cccccccc':{'days':[3]}},'history':[{'id':'aaaaaaaa','kind':'schedule'},{'id':'bbbbbbbb','kind':'schedule'}]},
'newActionAttendanceDemo':{'records':{'aaaaaaaa|2026-11-01':{'in':'09:00'},'bbbbbbbb|2026-11-01':{'in':'10:00'}}},
'newActionTasksV2':{'seeded':1,'tasks':[{'id':'t1','title':'Hisobot','assignees':[{'id':'aaaaaaaa'},{'id':'cccccccc'}],'pr':{'aaaaaaaa':{'status':'Yangi'},'cccccccc':{'status':'Yangi'}}},{'id':'t2','title':'Boshqa','assignees':[{'id':'bbbbbbbb'}],'pr':{'bbbbbbbb':{'status':'Yangi'}}}]},
'newActionSupporterV1':{'people':{'cccccccc':{'obs':[{'teacher':'Ali Teacher','points':10}],'works':{'2026-12-01':1}},'dddddddd':{'obs':[{'teacher':'Ali Teacher','points':9},{'teacher':'Vali Teacher','points':8}],'subs':[1]}}},
'newActionLedgerEditsV1':{'C|p1|G1|2026-12':{'del':True},'C|p2|G2|2026-12':{'del':True}},
'newActionEmployeeRoadmapDemoV1':{'tasks':[1],'teacher':[],'supporter':[],'assignments':{'teacher|Ali Teacher':{'draftGrade':'A'},'teacher|Vali Teacher':{'draftGrade':'B'},'supporter|Sup One':{'draftGrade':'C'}}},
'newActionPayrollDemoV1':{'seed2':True,'salaryVisibility':{'x':1},'approvals':[{'month':'2026-11','branch':'26-mikrorayon','rows':[{'name':'Sup One','accrued':1000},{'name':'Ali Teacher','accrued':9000}]},{'month':'2026-10','rows':[{'name':'Ali Teacher','accrued':5}]}]},
'newActionFinanceMockV1':{'payments':[{'id':1,'amount':100,'branch':'26-mikrorayon','phone':'+998911'}],'expenses':[{'id':2,'payrollWorker':'Sup One','payrollMonth':'2026-11','amount':50},{'id':3,'category':'Ijara','amount':700}],'debts':[{'id':4}],'payroll':[{'name':'Sup One','month':'2026-11'},{'name':'Ali Teacher'}]},
'newActionPayAdjustV1':[{'worker':'Sup One','amount':1,'kind':'fine'},{'worker':'Ali Teacher','amount':2}],
'newActionDirectorLeadsDemoV1':{'leads':[{'id':1,'phone':'+998'}]},'newActionStudentLedgerV1':{'by':{'p1':{'b':1}}},
'newActionDirectorSettingsDemoV1':{'rooms':[{'name':'1','branch':'26-mikrorayon'}],'branchGeo':{'26-mikrorayon':{'lat':1}}},
'newActionHolidaysV1':[],'newActionDemoOffV1':'1','newActionStaffRatingPubV1':{'v':1,'months':{'2026-12':{'rows':{'aaaaaaaa':{'name':'Ali Teacher'}}}}},
'newActionContentPlanV1':{'items':[]},'newActionVideoLibV1':{'list':[]},'newActionContentV1':{'items':{}},
}
seed="insert into public.branches values('%s','26-Mikrorayon'),('%s','21-Mikrorayon');"%(B26,B21)
seed+="insert into public.profiles(id,role,branch_id,full_name,phone,position) values "+",".join(f"('{U[k]}','{r}',{('%r'%b) if b else 'null'},'{n}','{ph}',null)" for k,r,b,n,ph in [('teacher','teacher',B26,'Ali Teacher','+998901111111'),('sup','supporter',B26,'Sup One','+998903333333'),('mk','marketing',None,'Mob','+998905555555'),('mgr','manager',B26,'Mgr','+998906666666'),('dir','super_admin',None,'Dir','+998907777777'),('t2','teacher',B21,'Vali Teacher','+998902222222'),('nobr','supporter',None,'Sup NB','+998904444444')])+";"
seed+="grant usage on schema public to authenticated, anon; insert into app_private.app_state_store(key,data,version) values "+",".join("('%s',$j$%s$j$::jsonb,1)"%(k,json.dumps(v,ensure_ascii=False)) for k,v in D.items())+";"
psql(seed)
def sess(who): return f"set request.jwt.claims='{{\"role\":\"authenticated\",\"sub\":\"{U[who]}\"}}'; set request.jwt.claim.sub='{U[who]}'; set role authenticated; "
def get(who,k):
    o=psql(sess(who)+f"select coalesce((select data::text from public.app_state where key='{k}'),'<none>')"); return None if o=='<none>' else json.loads(o)
def keys(who): return set(psql(sess(who)+"select string_agg(key,',') from public.app_state").split(',')) - {''}
def put(who,k,obj,ver=None):
    v=ver if ver is not None else psql(f"select coalesce((select version from app_private.app_state_store where key='{k}'),0)")
    rc,o,e=psql(sess(who)+f"select public.state_put('{k}',$j${json.dumps(obj,ensure_ascii=False)}$j$::jsonb,{v})",check=False); return rc==0,o or e
def store(k): o=psql(f"select coalesce((select data::text from app_private.app_state_store where key='{k}'),'null')"); return json.loads(o)
def reset(): psql("truncate app_private.app_state_store; "+"insert into app_private.app_state_store(key,data,version) values "+",".join("('%s',$j$%s$j$::jsonb,1)"%(k,json.dumps(v,ensure_ascii=False)) for k,v in D.items())+";")
DS='newActionDirectorSharedV1'
print('— OLDIN (production holati) —')
mm=prodmd5(); ok('sinov muhiti = production funksiyalari', mm==PROD, {k:(mm.get(k),PROD[k]) for k in PROD if mm.get(k)!=PROD[k]})
ok('oldin: supporter boshqa filial guruhlarini ham ko‘radi (muammo takrorlanadi)', len(get('sup',DS)['groups'])==3)
ok('oldin: mobilograf ham hamma o‘quvchini ko‘radi (muammo takrorlanadi)', len(get('mk',DS)['people'])==3)
ok('oldin: o‘qituvchi hamma o‘quvchini ko‘radi (muammo takrorlanadi)', len(get('teacher',DS)['people'])==3)
gA=dict(get('teacher','newActionStudentAppV1')); gA['u']={'p1':{'attempts':[]}}
put('teacher','newActionStudentAppV1',gA); ok('oldin: o‘qituvchi boshqa o‘quvchilar natijasini o‘chirib yubora oladi (muammo takrorlanadi)', 'p2' not in store('newActionStudentAppV1')['u']); reset()
print('— MIGRATSIYA —')
psql(f=MG); ok('migratsiya qo‘llandi', True)
print('— MOBILOGRAF —')
ok('mobilograf: hech qanday kalit o‘qilmaydi', keys('mk')==set(), keys('mk'))
ok('mobilograf: o‘quvchi bazasi ko‘rinmaydi', get('mk',DS) is None)
r=put('mk','newActionContentPlanV1',{'items':[1]}); ok('mobilograf: hech narsa yoza olmaydi', not r[0] and 'Ruxsat' in r[1], r)
print('— SUPPORTER —')
ks=keys('sup')
ok('supporter: moliya-menejment kalitlari yo‘q (lidlar, balans, qarz tuzatish, reestr, kontent, video)', not ks & {'newActionDirectorLeadsDemoV1','newActionStudentLedgerV1','newActionLedgerEditsV1','newActionStaffRegistryV1','newActionContentPlanV1','newActionVideoLibV1','newActionContentV1'}, ks)
d=get('sup',DS)
ok('supporter: faqat o‘z filiali guruhlari (G1, G3)', sorted(g['name'] for g in d['groups'])==['G1','G3'], d['groups'])
ok('supporter: guruh narxi yo‘q', all('price' not in g for g in d['groups']))
ok('supporter: o‘quvchilar ismi va telefoni bor', {p['name'] for p in d['people']}=={'Aziz','Dil'} and all(p.get('phone') for p in d['people']))
ok('supporter: PIN, izoh, manba yo‘q', all(set(p)<={'id','name','phone','phone2','directions'} for p in d['people']), d['people'])
ok('supporter: balans/va‘da yo‘q, davomat (marks) bor', all('balance' not in e and 'payPromise' not in e for e in d['enrollments']) and d['enrollments'][0]['marks']=={'2026-12-01':'present'}, d['enrollments'])
ok('supporter: hodisalardan faqat davomat va mavzu (to‘lov yo‘q)', {e['type'] for e in d['events']}=={'attendance','group-module'} and all(e['group'] in('G1','G3') for e in d['events']), d['events'])
ok('supporter: marketing ulushlari yo‘q', 'marketingShares' not in d)
ok('supporter: o‘quvchilarning xom test natijalari berilmaydi (ball reyting ro‘yxatidan)', get('sup','newActionStudentAppV1') is None)
ok('supporter: Kids ballari faqat o‘z filiali', set(get('sup','newActionKidsV1')['daily'])=={'p1','p3'})
o=get('sup','newActionStudentOutcomesV1'); ok('supporter: imtihon natijalari faqat o‘z filiali', [x['group'] for x in o['finalExams']]==['G1'] and [x['group'] for x in o['examRating']]==['G1'], o)
f=get('sup','newActionFinanceMockV1'); ok('supporter: moliyadan faqat o‘z avans/oylik qatori', f['payments']==[] and f['debts']==[] and [x.get('payrollWorker') for x in f['expenses']]==['Sup One'] and [x['name'] for x in f['payroll']]==['Sup One'], f)
p=get('sup','newActionPayrollDemoV1'); ok('supporter: oylik tasdiqlaridan faqat o‘ziniki', [[r['name'] for r in a['rows']] for a in p['approvals']]==[['Sup One']] and 'seed2' not in p, p)
ok('supporter: mukofot/jarimadan faqat o‘ziniki', [x['worker'] for x in get('sup','newActionPayAdjustV1')]==['Sup One'])
a=get('sup','newActionAttendanceV2'); ok('supporter: davomatdan faqat o‘z yozuvi', list(a['records'])==['cccccccc|2026-12-01'] and list(a['schedules'])==['cccccccc'], a)
t=get('sup','newActionTasksV2'); ok('supporter: faqat o‘ziga berilgan topshiriq, boshqaning javobi yo‘q', [x['id'] for x in t['tasks']]==['t1'] and list(t['tasks'][0]['pr'])==['cccccccc'], t)
ok('supporter: kuzatuvlardan faqat o‘ziniki', list(get('sup','newActionSupporterV1')['people'])==['cccccccc'])
ok('supporter: demo-o‘chirilgan belgisi o‘qiladi (panel haqiqiy rejimda ishlaydi)', get('sup','newActionDemoOffV1')=='1')
ok('filialsiz supporter: hech qaysi guruh ko‘rinmaydi', get('nobr',DS)['groups']==[])
r=put('sup',DS,get('sup',DS)); ok('supporter: o‘quvchi/guruh ma‘lumotini yoza olmaydi', not r[0] and 'Ruxsat' in r[1], r)
for k in ['newActionFinanceMockV1','newActionKidsV1','newActionStudentAppV1','newActionStudentOutcomesV1','newActionPayrollDemoV1']:
    r=put('sup',k,{'x':1}); ok(f'supporter: {k} yoza olmaydi', not r[0] and 'Ruxsat' in r[1], r)
a['records']['cccccccc|2026-12-02']={'in':'09:05'}; a['records']['aaaaaaaa|2026-12-02']={'in':'00:00'}; r=put('sup','newActionAttendanceV2',a); s=store('newActionAttendanceV2')
ok('supporter: o‘z keldi belgisi saqlanadi, boshqalarniki o‘zgarmaydi', r[0] and s['records']['cccccccc|2026-12-02']=={'in':'09:05'} and 'aaaaaaaa|2026-12-02' not in s['records'] and s['records']['bbbbbbbb|2026-12-01']=={'in':'10:00'} and s['schedules']==D['newActionAttendanceV2']['schedules'], (r,s))
t['tasks'][0]['pr']['cccccccc']={'status':'Bajarildi'}; t['tasks'].append({'id':'t9','assignees':[{'id':'cccccccc'}],'pr':{'cccccccc':{}}}); r=put('sup','newActionTasksV2',t); s=store('newActionTasksV2')
ok('supporter: o‘z topshiriq javobi saqlanadi, boshqaniki va ro‘yxat o‘zgarmaydi', r[0] and s['tasks'][0]['pr']['cccccccc']=={'status':'Bajarildi'} and s['tasks'][0]['pr']['aaaaaaaa']=={'status':'Yangi'} and [x['id'] for x in s['tasks']]==['t1','t2'], (r,s))
v=get('sup','newActionSupporterV1'); v['people']['cccccccc']['works']={'2026-12-02':5}; v['people']['dddddddd']={'obs':[]}; r=put('sup','newActionSupporterV1',v); s=store('newActionSupporterV1')
ok('supporter: o‘z ishlari saqlanadi, boshqa supporterniki o‘zgarmaydi', r[0] and s['people']['cccccccc']['works']=={'2026-12-02':5} and s['people']['dddddddd']==D['newActionSupporterV1']['people']['dddddddd'], (r,s))
r=put('sup','newActionSupBookingsV1',{'items':[{'id':'b1','sup':'cccccccc'},{'id':'b2','sup':'dddddddd'}]},0); ok('supporter: yangi qabul faqat o‘z grafigiga yoziladi', r[0] and [x['id'] for x in store('newActionSupBookingsV1')['items']]==['b1'], r)
psql("update app_private.app_state_store set data=data||'{\"items\":[{\"id\":\"b1\",\"sup\":\"cccccccc\"},{\"id\":\"z\",\"sup\":\"dddddddd\"}]}' where key='newActionSupBookingsV1'")
bk=get('sup','newActionSupBookingsV1'); ok('supporter: boshqa supporter qabullari ko‘rinmaydi', [x['id'] for x in bk['items']]==['b1'])
bk['items']=[]; r=put('sup','newActionSupBookingsV1',bk); ok('supporter: o‘z qabulini bekor qiladi, boshqaniki qoladi', r[0] and [x['id'] for x in store('newActionSupBookingsV1')['items']]==['z'], r)
def rpc(who,q): rc,o,e=psql(sess(who)+'select '+q,check=False); return o if rc==0 else 'ERR '+e
rb=lambda w:json.loads(rpc(w,"public.rating_board('2026-12')"))
ok('supporter: reyting ballari faqat o‘z filiali', {x['branch'] for x in rb('sup')}=={'26-mikrorayon'} and len(rb('sup'))==2, rb('sup'))
ok('filialsiz supporter: reyting bo‘sh', rb('nobr')==[])
ok('o‘qituvchi: umumiy reytingda hamma o‘quvchi (ism, guruh, ball), telefon/ID yo‘q', len(rb('t2'))==3 and set(rb('t2')[0])=={'name','group','branch','teacher','dir','pts','me'}, rb('t2'))
ok('mobilograf: reyting va xodimlar ro‘yxati yopiq', all(rpc('mk',q).startswith('ERR') for q in ["public.rating_board('2026-12')",'public.rating_stamp()','public.staff_directory()']))
ok('supporter: xodimlar ro‘yxati PINsiz', 'pin' not in rpc('sup','public.staff_directory()') and 'Ali Teacher' in rpc('sup','public.staff_directory()'))
zz=[psql(sess(w).replace('set role authenticated;','')+f"select app_private.staff_for('{B26}')::text||app_private.office_for('{B26}')::text") for w in ('sup','mk','mgr')]
ok('zaxira jadvallar: supporter/mobilograf yopiq, menejer ochiq', zz==['falsefalse','falsefalse','truetrue'], zz)
rc,_,e=psql(sess('sup')+"select public.state_del('newActionTasksV2')",check=False); ok('supporter: kalitni o‘chira olmaydi', rc!=0 and 'Ruxsat' in e)
reset()
print('— O‘QITUVCHI —')
d=get('teacher',DS)
ok('o‘qituvchi: faqat o‘z guruhi va o‘quvchilari', [g['name'] for g in d['groups']]==['G1'] and [p['id'] for p in d['people']]==['p1'] and [e['id'] for e in d['enrollments']]==['e1'] and {e['group'] for e in d['events']}=={'G1'}, d)
ok('o‘qituvchi: PIN yo‘q, o‘z o‘quvchisi telefoni bor', 'pin' not in d['people'][0] and d['people'][0]['phone'])
ok('o‘qituvchi: natijalar faqat o‘z o‘quvchilari', set(get('teacher','newActionStudentAppV1')['u'])=={'p1'} and set(get('teacher','newActionKidsV1')['daily'])=={'p1'})
ok('o‘qituvchi: ishlar, imtihonlar, xabarnomalar faqat o‘z guruhi', [x['id'] for x in get('teacher','newActionStudentWorksV1')['items']]==['w1'] and [x['group'] for x in get('teacher','newActionStudentOutcomesV1')['finalExams']]==['G1'] and [x['id'] for x in get('teacher','newActionNoticesV1')['items']]==['n1'])
ok('o‘qituvchi: xodim davomatidan faqat o‘ziniki', list(get('teacher','newActionAttendanceV2')['records'])==['aaaaaaaa|2026-12-01'])
ok('o‘qituvchi: lid, balans, moliya, oylik kalitlari yo‘q', not keys('teacher') & {'newActionDirectorLeadsDemoV1','newActionStudentLedgerV1','newActionFinanceMockV1','newActionPayrollDemoV1','newActionPayAdjustV1','newActionStaffRegistryV1'})
s=get('teacher','newActionSupporterV1')['people']; ok('o‘qituvchi: supporter kuzatuvidan faqat o‘ziga tegishlisi', all(all(o['teacher']=='Ali Teacher' for o in x['obs']) and set(x)=={'obs'} for x in s.values()) and len(s)==2, s)
ok('o‘qituvchi: qarz tuzatishlardan faqat o‘z o‘quvchilari', list(get('teacher','newActionLedgerEditsV1'))==['C|p1|G1|2026-12'])
ok('o‘qituvchi: reyting nusxasi o‘qiladi', get('teacher','newActionStaffRatingPubV1') is not None)
u=get('teacher','newActionStudentAppV1'); u['u']={'p1':{'attempts':[],'ext':{'a':1}},'p2':{'attempts':['buzildi']}}; r=put('teacher','newActionStudentAppV1',u); s=store('newActionStudentAppV1')
ok('o‘qituvchi: o‘z o‘quvchisiga ruxsat beradi, boshqalarniki o‘zgarmaydi va o‘chmaydi', r[0] and s['u']['p1']['ext']=={'a':1} and s['u']['p2']==D['newActionStudentAppV1']['u']['p2'] and 'p3' in s['u'], (r,s))
k=get('teacher','newActionKidsV1'); k['daily']['p1']['2026-12-02']=35; k['daily']['p2']={'2026-12-02':0}; r=put('teacher','newActionKidsV1',k); s=store('newActionKidsV1')
ok('o‘qituvchi: Kids ballari faqat o‘z o‘quvchilariga, `_scope` bazaga yozilmaydi', r[0] and s['daily']['p1']['2026-12-02']==35 and s['daily']['p2']==D['newActionKidsV1']['daily']['p2'] and '_scope' not in s, (r,s))
o=get('teacher','newActionStudentOutcomesV1'); o['finalExams']=[{'examId':'x1','studentId':'p1','group':'G1','score':90,'attempt':1},{'examId':'x2','studentId':'p2','group':'G2','score':1}]; o['examRating']=[]; r=put('teacher','newActionStudentOutcomesV1',o); s=store('newActionStudentOutcomesV1')
ok('o‘qituvchi: imtihon natijasi faqat o‘z guruhida yangilanadi/o‘chadi', r[0] and sorted((x['group'],x['score']) for x in s['finalExams'])==[('G1',90),('G2',60)] and [x['group'] for x in s['examRating']]==['G2'], (r,s))
a=get('teacher','newActionAttendanceV2'); a['records']['aaaaaaaa|2026-12-02']={'in':'08:00'}; a['records']['cccccccc|2026-12-02']={'in':'1'}; a['schedules']['aaaaaaaa']={'days':[]}; r=put('teacher','newActionAttendanceV2',a); s=store('newActionAttendanceV2')
ok('o‘qituvchi: faqat o‘z keldi belgisi, jadval o‘zgarmaydi', r[0] and s['records']['aaaaaaaa|2026-12-02']=={'in':'08:00'} and 'cccccccc|2026-12-02' not in s['records'] and s['schedules']['aaaaaaaa']=={'days':[1]}, (r,s))
n=get('teacher','newActionNoticesV1'); n['items'].append({'id':'n9','group':'G1','teacher':'Ali Teacher','text':'yangi'}); r=put('teacher','newActionNoticesV1',n); s=store('newActionNoticesV1')
ok('o‘qituvchi: xabarnoma qo‘shadi, boshqalarniki qoladi', r[0] and sorted(x['id'] for x in s['items'])==['n1','n2','n9'], (r,s))
w=get('teacher','newActionStudentWorksV1'); w['items'][0]['score']=30; r=put('teacher','newActionStudentWorksV1',w); s=store('newActionStudentWorksV1')
ok('o‘qituvchi: o‘z guruhi ishini baholaydi, boshqasi qoladi, v10 saqlanadi', r[0] and {x['id']:x.get('score') for x in s['items']}=={'w1':30,'w2':None} and s['v10']==1, (r,s))
# DS yozish: avvalgi qoida saqlanadi
d['groups'][0]['module']='4-1'; d['enrollments'][0]['marks']['2026-12-02']='present'; d['enrollments'][0]['balance']=999; r=put('teacher',DS,d); s=store(DS)
ok('o‘qituvchi: guruh moduli va davomat saqlanadi, balans va boshqa guruhlar o‘zgarmaydi', r[0] and s['groups'][0]['module']=='4-1' and s['groups'][1]==D[DS]['groups'][1] and s['enrollments'][0]['marks']['2026-12-02']=='present' and s['enrollments'][0]['balance']==-100000 and len(s['people'])==3 and s['people'][0]['pin']=='1234' and s['marketingShares']=={'s':5}, (r,s))
ok('o‘qituvchi: ko‘rinmagan hodisalar saqlanadi', sorted(x['id'] for x in s['events'])==['v1','v2','v3','v4','v5'], [x['id'] for x in s['events']])
reset()
# Tartib: boshqalarning qatorlari o'rnida qoladi, yangilari qo'shiladi
psql("update app_private.app_state_store set data=jsonb_set(data,'{items}','[{\"id\":\"a\",\"group\":\"G2\"},{\"id\":\"b\",\"group\":\"G1\",\"score\":1},{\"id\":\"c\",\"group\":\"G2\"},{\"id\":\"d\",\"group\":\"G1\"}]'), version=version+1 where key='newActionStudentWorksV1'")
w=get('teacher','newActionStudentWorksV1'); w['items']=[{'id':'new1','group':'G1'},{'id':'b','group':'G1','score':9},{'id':'new2','group':'G1'}]; r=put('teacher','newActionStudentWorksV1',w); s=store('newActionStudentWorksV1')
ok('o‘qituvchi: ro‘yxat tartibi saqlanadi (yangi boshida/oxirida, o‘chirilgani yo‘q, boshqa guruh joyida)', r[0] and [x['id'] for x in s['items']]==['new1','a','b','c','new2'] and s['items'][2]['score']==9, (r,s))
reset()
# Guruh yangi berilgan: o'qituvchi eski ko'rinish bilan yozsa, yangi guruhning eski yozuvlari yo'qolmasin
o=get('teacher','newActionStudentOutcomesV1'); k=get('teacher','newActionKidsV1'); u=get('teacher','newActionStudentAppV1')
psql("update app_private.app_state_store set data=jsonb_set(data,'{groups,1,teacherId}','\"aaaaaaaa\"'), version=version+1 where key='%s'"%DS)
o['finalExams']+= [{'examId':'x5','studentId':'p1','group':'G1','score':50,'attempt':1},{'examId':'x9','studentId':'p2','group':'G2','score':77,'attempt':1}]; r=put('teacher','newActionStudentOutcomesV1',o); s=store('newActionStudentOutcomesV1')
ok('guruh hozirgina berildi: eski ko‘rinishdagi yozuv uning natijalarini o‘chirmaydi, yangi natija ham saqlanadi', r[0] and sorted((x['group'],x['score']) for x in s['finalExams'])==[('G1',50),('G1',70),('G2',60),('G2',77)], (r,s))
o['finalExams'][-1]['score']=78; r=put('teacher','newActionStudentOutcomesV1',o); s=store('newActionStudentOutcomesV1')
ok('guruh hozirgina berildi: qayta saqlashda natija ikkilanmaydi, yangilanadi', r[0] and sorted((x['group'],x['score']) for x in s['finalExams'])==[('G1',50),('G1',70),('G2',60),('G2',78)], (r,s))
k['daily']['p2']={'2026-12-20':33}; r=put('teacher','newActionKidsV1',k); s=store('newActionKidsV1')
ok('o‘quvchi hozirgina qo‘shildi: oldingi kunlik ballari yo‘qolmaydi', r[0] and s['daily']['p2']=={'2026-12-01':20,'2026-12-20':33}, (r,s))
u['u']['p2']={'extra':{'a':1},'attempts':[]}; r=put('teacher','newActionStudentAppV1',u); s=store('newActionStudentAppV1')
ok('o‘quvchi hozirgina qo‘shildi: test natijalari yo‘qolmaydi', r[0] and s['u']['p2']=={'attempts':[{'group':'G2'}],'extra':{'a':1}} and '_scope' not in s, (r,s))
k=get('teacher','newActionKidsV1'); del k['daily']['p2']['2026-12-01']; r=put('teacher','newActionKidsV1',k); s=store('newActionKidsV1')
ok('yangilangandan keyin o‘qituvchi ballni o‘chira oladi', r[0] and s['daily']['p2']=={'2026-12-20':33}, (r,s))
reset()
a=get('teacher','newActionAttendanceDemo'); a['records']['aaaaaaaa|2026-12-03']={'in':'1'}; a['records']['bbbbbbbb|2026-11-01']={'in':'9'}; r=put('teacher','newActionAttendanceDemo',a); s=store('newActionAttendanceDemo')
ok('eski davomat nusxasi: faqat o‘z yozuvi', r[0] and s['records']=={'aaaaaaaa|2026-11-01':{'in':'09:00'},'aaaaaaaa|2026-12-03':{'in':'1'},'bbbbbbbb|2026-11-01':{'in':'10:00'}}, (r,s))
u=get('teacher','newActionStudentAppV1'); del u['_scope']; u['u']['p1']={'attempts':[]}; r=put('teacher','newActionStudentAppV1',u); ok('eski sahifa (doira belgisisiz) ham saqlaydi', r[0] and store('newActionStudentAppV1')['u']['p1']=={'attempts':[]} and 'p2' in store('newActionStudentAppV1')['u'], r)
reset()
ok('ikkinchi o‘qituvchi (Vali) o‘zining ikkala guruhini ko‘radi', sorted(g['name'] for g in get('t2',DS)['groups'])==['G2','G3'])
print('— MENEJER / DIREKTOR (o‘zgarmagan) —')
ok('menejer: o‘z filiali o‘quvchisi PIN bilan, boshqasi PINsiz (avvalgidek)', [p.get('pin') for p in get('mgr',DS)['people']]==['1234',None,'3456'])
ok('menejer: moliya, lidlar ko‘rinadi (avvalgidek)', {'newActionFinanceMockV1','newActionDirectorLeadsDemoV1','newActionStaffRegistryV1'} <= keys('mgr'))
ok('direktor: hammasini to‘liq ko‘radi', get('dir',DS)==D[DS] and keys('dir')==set(D))
f=get('mgr','newActionFinanceMockV1'); f['payments'].append({'id':9,'branch':'26-mikrorayon','amount':7}); r=put('mgr','newActionFinanceMockV1',f); ok('menejer: moliyaga yozadi (avvalgidek)', r[0] and any(x.get('id')==9 for x in store('newActionFinanceMockV1')['payments']), r)
rc,_,e=psql("set request.jwt.claims='{\"role\":\"anon\"}'; set role anon; select count(*) from public.app_state",check=False); ok('kirmagan odam o‘qiy olmaydi', rc!=0 or _=='0', _+e)
psql("alter table app_private.app_state_store disable trigger user" ,check=False)
print('— ROLLBACK —')
psql(f=RB); ok('rollback: funksiyalar aynan avvalgi holatga qaytadi', psql(FN)==BASE and prodmd5()==PROD); reset()
ok('rollback: supporter yana hammasini ko‘radi (eski holat)', len(get('sup',DS)['groups'])==3)
print(f'NATIJA: {OKN[0]} OK, {OKN[1]} FAIL'); sys.exit(1 if OKN[1] else 0)
