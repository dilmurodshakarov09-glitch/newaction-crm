import json,sys,subprocess,time,os,signal,tempfile
from playwright.sync_api import sync_playwright
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
PORT=int(os.environ.get('PORT','8766'))
srv=subprocess.Popen(['python3','-m','http.server',str(PORT),'--bind','127.0.0.1','--directory',REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1)
fails=[]
def ck(n,c,e=''):
    print(('OK   ' if c else 'FAIL ')+n,('' if c else str(e)[:400]))
    if not c: fails.append(n)
SEED={
 'newActionDirectorSharedV1':{'groups':[
   {'name':'A101','course':'Beginner','teacher':'Nodira Karimova','time':'09:00','duration':90,'room':'1-xona','days':['mon','wed','fri'],'branch':'26-mikrorayon','status':'Faol','capacity':20,'startDate':'2026-12-01','endDate':'2027-06-30'},
   {'name':'A102','course':'Pre-Intermediate','teacher':'Kamol Ergashev','time':'16:30','duration':90,'room':'2-xona','days':['mon','wed','fri'],'branch':'26-mikrorayon','status':'Faol','capacity':16},
   {'name':'A201','course':'IELTS','teacher':'Aziza X','time':'10:00','duration':90,'room':'1-xona','days':['tue','thu','sat'],'branch':'26-mikrorayon','status':'Faol','capacity':12},
   {'name':'B900','course':'Beginner','teacher':'Boshqa filial','time':'09:00','duration':90,'room':'1-xona','days':['mon','wed','fri'],'branch':'21-mikrorayon','status':'Faol'},
   {'name':'OLD1','course':'Beginner','teacher':'Arxivdagi','time':'11:00','duration':90,'room':'3-xona','days':['mon','wed','fri'],'branch':'26-mikrorayon','status':'Arxiv'},
   {'name':'C1','course':'General English','teacher':'Aralash','time':'12:00','duration':90,'room':'1-xona','days':['mon','sat'],'branch':'26-mikrorayon','status':'Faol','capacity':10},
   {'name':'<img src=x onerror=window.XSS=1>','course':'Rus tili','teacher':'T','time':'13:00','duration':90,'room':'2-xona','days':['mon'],'branch':'26-mikrorayon','status':'Faol'}],
  'people':[],
  'enrollments':[{'group':'A101','status':'Faol'},{'group':'A101','status':'Faol'},{'group':'A101','status':'Arxiv'},{'group':'A201','status':'Faol'}]},
 'newActionDirectorSettingsDemoV1':{'rooms':[{'name':'1-xona','branch':'26-mikrorayon'},{'name':'2-xona','branch':'26-mikrorayon'},{'name':'9-xona','branch':'21-mikrorayon'}],'holidays':[{'date':'2026-12-23'}]},
 'newActionStaffRegistryV1':{'list':[{'id':'S-021','name':'Test Supporter','role':'Supporter','position':'Supporter','phone':'+998 91 000 00 21','branch':'26-mikrorayon','pin':None,'status':'Faol','v':1}],'history':[]},
 'newActionAttendanceV2':{'records':{},'schedules':{'S-021':{'days':[1,2,3,4,5,6],'s1':'','e1':'','s2':'14:00','e2':'19:00'}},'history':[],'seed':0},
}
INIT="""(()=>{const seed=%s;try{if(!sessionStorage.getItem('__seeded')){for(const k in seed)localStorage.setItem(k,JSON.stringify(seed[k]));sessionStorage.setItem('__seeded','1')}sessionStorage.setItem('naSupporterSession','S-021')}catch(e){}})()""" % json.dumps(SEED)
try:
  with sync_playwright() as pw:
    br=pw.chromium.launch()
    ctx=br.new_context(viewport={'width':430,'height':900});pg=ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
    pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    pg.route(lambda u:not u.startswith('http://127.0.0.1'),lambda r:r.abort())
    pg.add_init_script(INIT)
    pg.clock.install(time='2026-12-21T10:00:00+05:00')
    pg.goto(f'http://127.0.0.1:{PORT}/supporter.html')
    pg.wait_for_selector('#sps-root .sps-grid',timeout=15000)
    ck('nav: 7 ta tugma',pg.locator('.mobile-nav button').count()==7)
    ck('home: Qabul kartasi bor',pg.locator('.sp-qabul').count()==1 and 'Bugun band vaqtlar: 0' in pg.inner_text('.sp-qabul'),pg.inner_text('.sp-qabul'))
    ck('home: Dars jadvali sarlavhasi va «Faqat ko‘rish»','26-mikrorayon' in pg.inner_text('.sps .panel-title') and 'Faqat ko‘rish' in pg.inner_text('.sps .panel-title'))
    ck('home: dushanba -> Toq kunlar tanlangan',pg.get_attribute('[data-sps-t=odd]','aria-selected')=='true' and 'Bugun · Dushanba' in pg.inner_text('.sps-day'))
    rows=pg.evaluate("()=>[...document.querySelectorAll('.sps-row .sps-name')].map(e=>e.textContent)")
    ck('xonalar: faqat o‘z filiali (1-xona, 2-xona), arxiv xonasi/9-xona yo‘q',rows==['1-xona','2-xona'],rows)
    ls=pg.evaluate("()=>[...document.querySelectorAll('.sps-lesson')].map(e=>e.querySelector('.sps-code').textContent+'|'+e.querySelector('.sps-count').textContent+'|'+e.style.left)")
    ck('toq: A101 (2/20) va A102, boshqa filial/arxiv yo‘q',any(x.startswith('A101|2/20') for x in ls) and any(x.startswith('A102|') for x in ls) and not any('B900' in x or 'OLD1' in x for x in ls),ls)
    ck('A101 09:00 -> left 0%',any(x.startswith('A101|') and x.endswith('|0%') for x in ls),ls)
    ck('XSS: nom matn sifatida chiqadi',pg.evaluate("()=>window.XSS")is None and pg.locator('.sps-code',has_text='<img').count()==1)
    ck('faqat ko‘rish: jadvalda tugma/havola/forma yo‘q (tab va tanlov bundan mustasno)',pg.locator('#sps-root .sps-lesson button, #sps-root .sps-lesson a, #sps-root .sps-lesson [data-group], #sps-root .sps-lesson input').count()==0 and pg.locator('#sps-root button').count()==3)
    pg.click('.sps-lesson >> nth=0');ck('dars katagini bosish faqat ko‘rish oynasini ochadi (tahrirlash yo‘q)',pg.locator('dialog.spg-dlg').count()==1 and pg.locator('dialog.spg-dlg :is(input,select,textarea,form)').count()==0);pg.click('dialog.spg-dlg [data-x]');pg.wait_for_timeout(150)
    ck('hozir chizig‘i (10:00) bor',pg.locator('.sps-now').count()==1 and 'calc(92px + (100% - 92px) * 0.0714' in pg.get_attribute('.sps-now','style'))
    pg.click('[data-sps-t=even]');ck('juft: A201 ko‘rinadi, A101 yo‘q',pg.locator('.sps-code',has_text='A201').count()==1 and pg.locator('.sps-code',has_text='A101').count()==0 and pg.locator('.sps-now').count()==0)
    pg.click('[data-sps-t=other]');ck('boshqa: faqat aralash kunli guruh (C1)',pg.locator('.sps-lesson').count()==1 and pg.locator('.sps-code',has_text='C1').count()==1)
    pg.click('[data-sps-t=odd]');pg.select_option('#sps-view','compact');ck('ixcham ko‘rinish',pg.locator('.sps-scroll.sps-compact').count()==1)
    pg.select_option('#sps-view','full')
    # skroll saqlanadi
    pg.evaluate("()=>{document.querySelector('.sps-scroll').scrollLeft=333}");pg.wait_for_timeout(100)
    pg.evaluate("()=>window.dispatchEvent(new StorageEvent('storage',{key:'x'}))");pg.wait_for_timeout(100)
    ck('qayta chizilganda gorizontal skroll saqlanadi',abs(pg.evaluate("()=>document.querySelector('.sps-scroll').scrollLeft")-333)<3,pg.evaluate("()=>document.querySelector('.sps-scroll').scrollLeft"))
    # ---------- Qabul
    pg.click('.mobile-nav [data-view=booking]');pg.wait_for_selector('#sbk-root .sbk-day')
    ck('qabul: 7 kun, bugun 14:00–18:30 (10 slot)',pg.locator('.sbk-day').count()==7 and pg.locator('.sbk-s').count()==10)
    ck('qabul: 23-dek bayram -> ish vaqti yo‘q',(pg.click('.sbk-day >> nth=2'),'ish vaqti yo‘q' in pg.inner_text('.sbk-empty'))[1])
    pg.click('.sbk-day >> nth=0')
    pg.click('.sbk-s.free >> nth=0');pg.click('.sbk-s.free >> nth=0');pg.click('[data-sbk=book]');pg.wait_for_selector('dialog.sbk-dlg')
    pg.fill('dialog [name=name]','Test Oquvchi');pg.fill('dialog [name=group]','A101');pg.fill('dialog [name=module]','Module 3');pg.click('dialog button[type=submit]');pg.wait_for_timeout(200)
    it=pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionSupBookingsV1')||'{}').items||[]")
    ck('qabul: 2 yozuv saqlandi (S-021, 14:00 va 14:30)',len(it)==2 and sorted(x['time'] for x in it)==['14:00','14:30'] and all(x['sup']=='S-021' and x['date']=='2026-12-21' for x in it),it)
    # o'quvchi yozilgani (boshqa qurilma) sinxron orqali keladi
    pg.evaluate("""()=>{const k='newActionSupBookingsV1',v=JSON.parse(localStorage.getItem(k));v.items.push({id:'srv1',sup:'S-021',date:'2026-12-21',time:'16:00',kind:'student',name:'Server Oquvchi',group:'B7',module:'M2',note:'',by:'student',pid:'9',at:'2026-12-21T09:00:00'});const nv=JSON.stringify(v);localStorage.setItem(k,nv);window.dispatchEvent(new StorageEvent('storage',{key:k,newValue:nv}))}""")
    pg.wait_for_timeout(300)
    ck('qabul: sinxronlangan o‘quvchi bandi ko‘rinadi',pg.locator('.sbk-grid',has_text='Server Oquvchi').count()==1)
    # tanlov qayta chizilganda saqlanadi
    pg.click('.sbk-s.free >> nth=0')
    pg.evaluate("()=>window.dispatchEvent(new StorageEvent('storage',{key:'newActionDirectorSharedV1'}))");pg.wait_for_timeout(300)
    ck('qabul: tashqi storage hodisasida tanlov yo‘qolmaydi',pg.locator('.sbk-s.sel').count()==1)
    # 1 daqiqalik interval yoki boshqa hodisalar bosh sahifaga o'tganda
    pg.click('.mobile-nav [data-view=home]');pg.wait_for_selector('#sps-root .sps-grid')
    ck('home: Qabul kartasi yangilangan (bugun 3 ta)','Bugun band vaqtlar: 3' in pg.inner_text('.sp-qabul'),pg.inner_text('.sp-qabul'))
    ck('home: yaqin bandlar ro‘yxatida ism va guruh','Test Oquvchi' in pg.inner_text('.sp-qabul') and 'A101 · Module 3' in pg.inner_text('.sp-qabul'))
    pg.click('.sp-qabul [data-go=booking]');pg.wait_for_selector('#sbk-root .sbk-day')
    ck('«Grafik →» tugmasi qabul bo‘limini ochadi',pg.locator('.mobile-nav [data-view=booking].active').count()==1)
    # vazifalar -> qaytish: ishlayapti, xato yo'q
    pg.click('.mobile-nav [data-view=tasks]');pg.wait_for_timeout(200);pg.click('.mobile-nav [data-view=booking]');pg.wait_for_selector('#sbk-root .sbk-day')
    ck('qayta kirganda grafik yana ishlaydi',pg.locator('.sbk-s').count()==10 and pg.locator('.sbk-grid',has_text='Test Oquvchi').count()==1)
    pg.screenshot(path=''+os.path.join(tempfile.gettempdir(),'sup_booking.png')+'')
    pg.click('.mobile-nav [data-view=home]');pg.wait_for_selector('#sps-root .sps-grid');pg.screenshot(path=''+os.path.join(tempfile.gettempdir(),'sup_home.png')+'',full_page=True)
    ck('konsolda xato yo‘q',not errs,errs)
    br.close()
finally:
    srv.terminate();srv.wait(timeout=5)
print('FAILS:',fails);sys.exit(1 if fails else 0)
