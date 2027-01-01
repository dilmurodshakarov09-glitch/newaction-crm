#!/usr/bin/env python3
"""Xodimlar reytingi parity testi.
director.html hisoblab yozgan tayyor nusxani (newActionStaffRatingPubV1) supporter.html (NaRating, teacher.html bilan bir xil modul)
BIR XIL ball bilan ko'rsatishini va modul teacher.html nusxasi ekanini tekshiradi.
Playwright (Chromium), soxta vaqt (Dekabr va Yanvar), soxta ma'lumot: haqiqiy ma'lumotga tegilmaydi.
Ishlatish: python3 tests/rating/parity.py   (yoki tests/rating/run.sh)"""
import json,re,sys,os,tempfile,subprocess,threading,http.server,socketserver,functools,datetime
from playwright.sync_api import sync_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
def module_of(fname,marker):
    s=open(os.environ.get('PARITY_'+fname.split('.')[0].upper()) or os.path.join(ROOT,fname),encoding='utf-8').read()
    ms=[m.group(1) for m in re.finditer(r'<script>(.*?)</script>',s,re.S) if marker in m.group(1)]
    assert len(ms)==1,(fname,len(ms)); return ms[0]
NA_LATE="window.NA_LATE=function(inHM,startHM){function m(x){var p=String(x||'').match(/^(\\d{1,2}):(\\d{2})/);return p?+p[1]*60+ +p[2]:null}var a=m(inHM),b=m(startHM);if(a==null||b==null)return 0;var d=a-b;if(d<-2)return 0;return Math.max(1,d+2)};"
HEAD_DIR='''<!doctype html><html><head><meta charset="utf-8"></head><body><nav><a data-view="marketing">M</a></nav><main></main>
<script>window.NA_DEMO_OFF=()=>true;'''+NA_LATE+'''
window.DirectorStore={settings:()=>{try{return JSON.parse(localStorage.getItem('newActionDirectorSettingsDemoV1')||'{}')}catch(e){return {}}}};
window.showDirectorView=v=>{document.querySelectorAll('.view-section').forEach(x=>x.hidden=x.id!=='view-'+v)};window.directorToast=()=>{};
const P=new URLSearchParams(location.search).get('panel')||'director';
window.NewActionStaff={panel:()=>P,branch:()=>'',me:()=>({name:'Dilmurod'})};window.NewActionManagerStaffBranch='';
</script><script>RATING_MONTH</script><script>%s</script></body></html>'''
HEAD_DIR=HEAD_DIR.replace('RATING_MONTH',open(os.path.join(ROOT,'rating-month.js'),encoding='utf-8').read().replace('%','%%'))
HEAD_SUP='''<!doctype html><html><head><meta charset="utf-8"></head><body><div id="sp-view"></div>
<script>window.NA_DEMO_OFF=()=>true;'''+NA_LATE+'''</script><script>%s</script>
<script>const ME='%s';const root=document.querySelector('#sp-view');function render(){root.innerHTML='<div id="nr-root">'+window.NaRating.html(ME)+'</div>'}render();window.NaRating.bind(root,render);</script></body></html>'''
def h(v):
    x=5381
    for c in str(v): x=((x*33)&0xFFFFFFFF)^ord(c)
    return 1000+x%2000000000
def iso(d):return d.isoformat()
def seed():
    reg={'list':[
     {'id':'t1001aaaa-1','name':'Nodira Karimova','role':'O‘qituvchi','branch':'26-mikrorayon','status':'Faol'},
     {'id':'t2002bbbb-2','name':'Kamol Ergashev','role':'O‘qituvchi','branch':'21-mikrorayon','status':'Faol'},
     {'id':'a3003cccc-3','name':'Umida Admin','role':'Administrator','branch':'26-mikrorayon','status':'Faol'},
     {'id':'a4004dddd-4','name':'Nafisa Admin','role':'Administrator','branch':'21-mikrorayon','status':'Faol'},
     {'id':'s5005eeee-5','name':'Shaxnaz Supporter','role':'Supporter','branch':'21-mikrorayon','status':'Faol'},
     {'id':'s6006ffff-6','name':'Ziyada Supporter','role':'Supporter','branch':'26-mikrorayon','status':'Faol'},
     {'id':'m7007gggg-7','name':'Menejer Bir','role':'Filial menejeri','branch':'21-mikrorayon','status':'Faol'}]}
    recs={}
    def put(rid,day,i1,o1,i2='13:50',o2='18:00'):
        recs[f'{rid}|2026-12-{day:02d}']={'in1':i1,'out1':o1,'in2':i2,'out2':o2}
    for rid in ['t1001aaaa-1','t2002bbbb-2','a3003cccc-3','a4004dddd-4','s5005eeee-5','s6006ffff-6']:
        for d in range(1,19):
            w=datetime.date(2026,12,d).weekday()   # 0=Du ... 6=Ya
            if w==6 or d==8:continue                # yakshanba va bayram: yozuv yo'q
            put(rid,d,'08:50','13:00')
    # kechikishlar va kelmagan kunlar
    put('s5005eeee-5',2,'09:25','13:00'); put('s5005eeee-5',3,'09:40','13:00')       # 2 ta kechikish
    del recs['s5005eeee-5|2026-12-10']                                                 # 1 ta kelmagan (Payshanba)
    put('s6006ffff-6',4,'08:50','13:00',i2='14:30')                                    # 2-smena kechikish
    del recs['t1001aaaa-1|2026-12-11']; put('t2002bbbb-2',9,'09:05','13:00')
    put('a3003cccc-3',5,'09:20','13:00'); del recs['a4004dddd-4|2026-12-12']
    att={'records':recs,'schedules':{'s6006ffff-6':{'days':[1,2,3,4,5],'s1':'09:00','e1':'13:00','s2':'14:00','e2':'18:00'}}}
    people=[{'id':'p%d'%i,'name':'O‘quvchi %d'%i,'phone':'+998 90 111 %02d %02d'%(i//100,i%100)} for i in range(1,60)]
    enr=[{'id':'e%d'%i,'personId':'p%d'%i,'status':'Faol','group':'G1' if i<=30 else 'G2'} for i in range(1,56)]
    ev=[{'id':'x1','type':'exit','exitType':'Sinov darsidan keyin ketti','date':'2026-12-05','group':'G1','personId':'p1','name':'Ketgan Bir'},
        {'id':'x2','type':'exit','exitType':'Sinov darsidan keyin ketti','date':'2026-12-09','group':'G1','personId':'p2'},
        {'id':'x3','type':'exit','exitType':'Sinov darsidan keyin ketti','date':'2026-12-10','group':'G2','personId':'p40','teacher':'Kamol Ergashev'}]
    shared={'people':people,'enrollments':enr,'events':ev,'groups':[{'name':'G1','teacher':'Nodira Karimova'},{'name':'G2','teacher':'Kamol Ergashev'}]}
    def lead(i,name,status,created,creator,ph):return {'id':i,'name':name,'phone':ph,'status':status,'created':created,'creator':creator,'branch':'21-mikrorayon'}
    leads={'leads':[lead(1,'a','Lidda','2026-12-03','Umida Admin','+998 90 222 00 01'),lead(2,'b','Sinov darsida','2026-12-04','Umida Admin','+998 90 222 00 02'),
        lead(3,'c','Faol','2026-12-05','Umida Admin','+998 90 111 00 03'),lead(4,'d','Sinov darsidan keyin o‘chirildi','2026-12-06','Umida Admin','+998 90 222 00 04'),
        lead(5,'e','Faol','2026-12-07','Nafisa Admin','+998 90 111 00 04'),lead(6,'f','Sinov darsida','2026-12-08','Nafisa Admin','+998 90 222 00 06'),lead(7,'g','Lidda','2026-12-09','Nafisa Admin','+998 90 222 00 07')]}
    fin={'payments':[{'kind':'payment','purpose':'Kurs','amount':250000,'date':'2026-12-08','personId':'p3','phone':'+998 90 111 00 03'},
        {'kind':'payment','purpose':'Kurs','amount':250000,'date':'2026-12-09','personId':'p4','phone':'+998 90 111 00 04'}],'debts':[]}
    rating={'realV':1,'awards':[],'adminPenalties':[{'pid':'ap1','id':h('a3003cccc-3'),'month':'2026-12','points':3,'reason':'Izoh yo‘q'}],
        'teacherDiscipline':[{'key':'t1001aaaa-1','month':'2026-12','points':2,'reason':'Xona tozaligi','actor':'Admin'}],
        'teacherRoadmap':[{'key':'t2002bbbb-2','month':'2026-12','points':4,'reason':'Vazifa kech','actor':'Direktor'}],
        'supporterRoadmapPenalties':[{'pid':'sp1','id':h('s5005eeee-5'),'key':'s5005eeee-5','month':'2026-12','points':6,'reason':'Roadmap kech','actor':'Mr John','role':'Filial menejeri'}],
        'supporterEntries':{},'activeSnap':{'2026-12':{'Nodira Karimova':28}}}
    supv={'people':{'s5005eeee-5':{'obs':[{'teacher':'Nodira Karimova','group':'G1','date':'2026-12-03','note':'Yaxshi dars'},{'teacher':'Kamol Ergashev','group':'G2','date':'2026-12-04','note':'Faol'}],'subs':[{'id':1,'teacher':'Nodira Karimova','group':'G1','date':'2026-12-05'}]},
                       's6006ffff-6':{'obs':[{'teacher':'Kamol Ergashev','group':'G2','date':'2026-12-02','note':'Izoh'}],'subs':[]}}}
    settings={'rooms':[],'courses':[],'holidays':[{'date':'2026-12-08','name':'Bayram'}]}
    return {'newActionStaffRegistryV1':reg,'newActionAttendanceV2':att,'newActionDirectorSharedV1':shared,'newActionDirectorLeadsDemoV1':leads,
            'newActionFinanceMockV1':fin,'newActionDirectorRatingDemoV1':rating,'newActionSupporterV1':supv,'newActionDirectorSettingsDemoV1':settings}
def init_js(S):
    return "if(!localStorage.getItem('__seeded')){const S=%s;for(const k in S)localStorage.setItem(k,JSON.stringify(S[k]));localStorage.setItem('__seeded','1')}"%json.dumps(S)
def num(t):
    m=re.match(r'^\s*(-?\d+)',t);return int(m.group(1)) if m else None
def main():
    tmp=tempfile.mkdtemp(prefix='ratpar-')
    open(tmp+'/dir.html','w',encoding='utf-8').write(HEAD_DIR%module_of('director.html','supporterPenaltyBlock').replace('</script>','<\\/script>'))
    sup_mod=module_of('supporter.html','window.NaRating=(function(){')
    open(tmp+'/sup.html','w',encoding='utf-8').write(HEAD_SUP%(sup_mod,'Shaxnaz Supporter'))
    Handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=tmp)
    class Q(Handler.func):
        def log_message(self,*a):pass
    Handler=functools.partial(Q,directory=tmp)
    srv=socketserver.TCPServer(('127.0.0.1',0),Handler);port=srv.server_address[1]
    th=threading.Thread(target=srv.serve_forever,daemon=True);th.start()
    S=seed();fails=[];checked=0
    if module_of('teacher.html','window.NaRating=(function(){')!=sup_mod:fails.append('supporter.html NaRating teacher.html nusxasi emas: python3 tools/gen_supporter_rating.py')
    try:
        with sync_playwright() as pw:
            br=pw.chromium.launch()
            for label,now,months in [('Dekabr (joriy oy)',datetime.datetime(2026,12,19,7,0,tzinfo=datetime.timezone.utc),['2026-12']),
                                     ('Yanvar (Dekabr yakunlangan)',datetime.datetime(2027,1,15,7,0,tzinfo=datetime.timezone.utc),['2027-01','2026-12'])]:
                ctx=br.new_context();pg=ctx.new_page();errs=[]
                pg.on('pageerror',lambda e:errs.append(str(e)))
                pg.clock.install(time=now);pg.add_init_script(init_js(S))
                pg.goto(f'http://127.0.0.1:{port}/dir.html?panel=director');pg.wait_for_timeout(300)
                pg.evaluate("()=>{showDirectorView('rating')}");pg.wait_for_timeout(300)
                pg.clock.fast_forward(7000);pg.wait_for_timeout(200)   # director tayyor nusxani (newActionStaffRatingPubV1) yozadi
                if not pg.evaluate("()=>localStorage.getItem('newActionStaffRatingPubV1')"):fails.append((label,'director tayyor nusxani yozmadi'));break
                sp=ctx.new_page();sp.on('pageerror',lambda e:errs.append('sup:'+str(e)))
                sp.goto(f'http://127.0.0.1:{port}/sup.html');sp.wait_for_timeout(300)
                for mo in months:
                    pg.select_option('#r-month',mo);pg.wait_for_timeout(200)
                    D=pg.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('#r-rows tr')].map(tr=>[tr.querySelector('.rt-who button').textContent.trim(),{parts:[...tr.querySelectorAll('.rt-m b')].map(b=>b.textContent.trim().replace(/\\s+/g,' ')),total:tr.querySelector('.rt-tot b').textContent.trim()}]))""")
                    sp.select_option('select[data-nr=m]',mo);sp.wait_for_timeout(150)
                    names=sp.evaluate("()=>[...document.querySelectorAll('.nr-card .nr-head')].map(b=>b.closest('.nr-card').querySelector('.nr-nm b').textContent.replace(' · siz',''))")
                    ids=sp.evaluate("()=>[...document.querySelectorAll('.nr-card button.nr-head')].map(b=>b.dataset.nrop)")
                    Sx={}
                    for nm,i in zip(names,ids):
                        sp.click(f'button[data-nrop="{i}"]');sp.wait_for_timeout(80)
                        r=sp.evaluate("""()=>{const c=document.querySelector('.nr-card .nr-det');if(!c)return null;const card=c.closest('.nr-card');return {parts:[...c.querySelectorAll(':scope > div')].slice(0,-1).map(d=>d.querySelector('b').textContent.trim()),total:card.querySelector('.nr-sc').textContent.trim(),ev:[...card.querySelectorAll('.nr-ev li')].length}}""")
                        Sx[nm]=r
                    if set(D)!=set(Sx):fails.append((label,mo,'xodimlar to‘plami farq',sorted(D),sorted(Sx)))
                    for nm in D:
                        d=D[nm];x=Sx.get(nm)
                        if not x:continue
                        dp=[num(v) for v in d['parts'] if v];sx=[num(v) for v in x['parts']];checked+=1
                        if dp!=sx or num(d['total'])!=num(x['total']):fails.append((label,mo,nm,d['parts'],x['parts'],d['total'],x['total']))
                    me=Sx.get('Shaxnaz Supporter')
                    if not me or me['ev']!=4:fails.append((label,mo,'o‘z qatorida dalil (4 ta) ko‘rinmadi',me))
                    others=[n for n in Sx if n!='Shaxnaz Supporter' and Sx[n] and Sx[n]['ev']]
                    if others:fails.append((label,mo,'boshqalarning dalili ko‘rinib qoldi',others))
                    print(label,mo,'→ solishtirildi:',len(D),'xodim',(' | Shaxnaz: '+str(Sx.get('Shaxnaz Supporter',{}).get('parts'))) )
                if errs:fails.append((label,'sahifa xatolari',errs))
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    print('Tekshirilgan juftliklar:',checked)
    if fails:
        print('XATO:');[print(' ',f) for f in fails];sys.exit(1)
    print('PARITY OK: supporter paneli director hisobi bilan bir xil')
if __name__=='__main__':main()
