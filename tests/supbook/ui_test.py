import json,sys
from playwright.sync_api import sync_playwright
import os
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
SRC=open(os.path.join(ROOT,'supbook.js'),encoding='utf-8').read()
HTML='<!doctype html><html><head><meta charset=utf-8><title>t</title></head><body><div id=host></div></body></html>'
fails=[]
def ck(n,c,e=''):
    print(('OK   ' if c else 'FAIL ')+n,('' if c else e))
    if not c: fails.append(n)
def page_for(br,clock='2026-12-19T10:00:00+05:00'):
    ctx=br.new_context(viewport={'width':420,'height':900});pg=ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.clock.install(time=clock)
    pg.route('http://sbk.test/**',lambda r:r.fulfill(status=200,content_type='text/html',body=HTML))
    pg.goto('http://sbk.test/t.html');pg.add_script_tag(content=SRC)
    return ctx,pg,errs
with sync_playwright() as pw:
    br=pw.chromium.launch()
    # ---------- 0) slotsFromSched
    ctx,pg,errs=page_for(br)
    r=pg.evaluate("""()=>{const f=SupBook.slotsFromSched;return{
      shaxnaz:f({s1:'',e1:'',s2:'14:00',e2:'19:00'}),ziyada:f({s1:'09:00',e1:'12:30',s2:'',e2:''}),
      def:f({s1:'09:00',e1:'13:00',s2:'14:00',e2:'18:00'}),unal:f({s1:'10:40',e1:'13:00',s2:'',e2:''}),none:f({}),bad:f({s1:'xx',e1:'13:00'}),short:f({s1:'09:10',e1:'09:50'})}}""")
    ck('shaxnaz 14:00-19:00: oxirgi 17:30',r['shaxnaz']==['14:00','14:30','15:00','15:30','16:00','16:30','17:00','17:30'],str(r['shaxnaz']))
    ck('ziyada 09:00-12:30 oxirgi 12:00',r['ziyada'][-1]=='12:00' and len(r['ziyada'])==7,str(r['ziyada']))
    ck('standart 15 ta (1-mahal oxirgi 12:00, 2-mahal 17:30)',len(r['def'])==15 and '12:00' in r['def'] and '12:30' not in r['def'] and '13:00' not in r['def'] and '13:30' not in r['def'] and r['def'][-1]=='17:30')
    ck('10:40 -> 11:00 dan',r['unal'][0]=='11:00' and r['unal'][-1]=='12:00',str(r['unal']))
    ck('bo‘sh/xato -> []',r['none']==[] and r['bad']==[] and r['short']==[])
    ctx.close()

    # ---------- 1) O'QUVCHI REJIMI (soxta server)
    ctx,pg,errs=page_for(br)
    pg.evaluate("""()=>{
      const today='2026-12-19',mk=(d,s)=>({date:d,dow:new Date(d+'T12:00:00Z').getUTCDay(),slots:s});
      const days=[];for(let i=0;i<7;i++){const d=new Date(Date.UTC(2026,11,19+i,12)).toISOString().slice(0,10),dw=new Date(d+'T12:00:00Z').getUTCDay();
        days.push(mk(d,{S1:dw===0?[]:['14:00','14:30','15:00','15:30','16:00','16:30'],S2:dw===0?[]:['09:00','09:30','10:00']}))}
      window.SRV={board:{now:'2026-12-19T10:00',branches:['26-mikrorayon'],supporters:[{id:'S1',name:'Shaxnaz supporter',branch:'26-mikrorayon'},{id:'S2',name:'Ziyada supporter',branch:'26-mikrorayon'}],days,
        items:[{sup:'S1',date:'2026-12-20',time:'14:30'},{sup:'S1',date:'2026-12-20',time:'15:00',id:'m1',mine:true,name:'Men',group:'A1',module:'Module 2',note:'savol'}]},calls:[]};
      const clone=x=>JSON.parse(JSON.stringify(x));
      window.cfg={mode:'student',accent:'#751d35',defaults:{name:'Aliyev Vali',group:'A123',module:'Module 3'},toast:m=>{window.TOASTS=(window.TOASTS||[]);window.TOASTS.push(m)},
        load:async()=>clone(SRV.board),
        book:async r=>{SRV.calls.push(['book',r]);if(r.slots.includes('16:00')&&r.date==='2026-12-20')throw new Error('Bu vaqt band (16:00). Sahifani yangilang.');r.slots.forEach(t=>SRV.board.items.push({sup:r.sup,date:r.date,time:t,id:'n'+t,mine:true,name:r.name,group:r.group,module:r.module,note:r.note}));return clone(SRV.board)},
        cancel:async it=>{SRV.calls.push(['cancel',it.id]);SRV.board.items=SRV.board.items.filter(x=>x.id!==it.id);return clone(SRV.board)}};
      window.INST=SupBook.mount(document.getElementById('host'),cfg)}""")
    pg.wait_for_selector('.sbk-day');
    ck('o‘quvchi: 2 supporter tugmasi',pg.locator('.sbk-sup').count()==2)
    ck('o‘quvchi: 7 kun',pg.locator('.sbk-day').count()==7)
    ck('o‘quvchi: bugun 10:00 da 14:00.. hammasi bo‘sh (6 ta)',pg.locator('.sbk-s.free').count()==6)
    ck('o‘quvchi: Yakshanba (20-dek) dam olish emas? (20-dek=Yak)', 'dam olish' in pg.locator('.sbk-day').nth(1).inner_text())
    pg.click('.sbk-day >> nth=2')  # 21-dek Du
    ck('o‘quvchi: 21-dek 6 ta slot',pg.locator('.sbk-s').count()==6)
    pg.click('.sbk-sup >> nth=1');ck('o‘quvchi: Ziyada 3 ta slot',pg.locator('.sbk-s').count()==3)
    pg.click('.sbk-sup >> nth=0')
    # busy / mine on 20-dek is Sunday -> slots [] ; use items on a workday: modify SRV
    pg.evaluate("()=>{SRV.board.items=[{sup:'S1',date:'2026-12-21',time:'14:30'},{sup:'S1',date:'2026-12-21',time:'15:00',id:'m1',mine:true,name:'Men',group:'A1',module:'Module 2',note:'savol'}];INST.refresh()}")
    pg.wait_for_timeout(100)
    pg.click('.sbk-day >> nth=2')
    st=pg.evaluate("()=>[...document.querySelectorAll('.sbk-s')].map(b=>b.className.replace('sbk-s ','')+':'+b.querySelector('small').textContent)")
    ck('o‘quvchi: 14:30 busy (ism yo‘q), 15:00 mine',st[1].startswith('busy:Band') and st[2].startswith('mine:Siz'),str(st))
    pg.click('.sbk-s.busy');ck('o‘quvchi: boshqaning bandi bosilsa toast',any('band' in t for t in pg.evaluate("()=>window.TOASTS||[]")))
    ck('o‘quvchi: boshqaning bandida dialog ochilmadi',pg.locator('dialog').count()==0)
    # tanlash
    pg.click('.sbk-s.free >> nth=0');ck('o‘quvchi: shu kuni yozilgan — ikkinchisi tanlanmaydi',pg.locator('.sbk-s.sel').count()==0 and any('Bir kunda faqat bitta' in t for t in pg.evaluate("()=>window.TOASTS||[]")))
    pg.click('.sbk-day >> nth=3');pg.click('.sbk-s >> nth=2');pg.click('.sbk-s >> nth=0')
    ck('o‘quvchi: ikkinchi vaqt bosilsa birinchisi o‘rniga tanlanadi',pg.locator('.sbk-s.sel').count()==1 and '1 ta vaqt' in pg.inner_text('.sbk-bar'),pg.inner_text('.sbk-bar') if pg.locator('.sbk-bar').count() else '')
    pg.click('[data-sbk=book]');pg.wait_for_selector('dialog.sbk-dlg')
    v=pg.evaluate("()=>{const f=document.querySelector('dialog form').elements;return[f.name.value,f.group.value,f.module.value,f.note.value]}")
    ck('o‘quvchi: forma oldindan to‘ldirilgan',v==['Aliyev Vali','A123','Module 3',''],str(v))
    ck('o‘quvchi: «Faqat izoh» tugmasi yo‘q',pg.locator('.sbk-seg').count()==0)
    # majburiy
    pg.fill('dialog [name=name]','');pg.click('dialog button[type=submit]')
    ck('o‘quvchi: ism bo‘sh -> xato, server chaqirilmadi',pg.inner_text('dialog [data-err]')=='Ism va familiyani kiriting.' and pg.evaluate("()=>SRV.calls.length")==0)
    pg.fill('dialog [name=name]','Aliyev Vali');pg.fill('dialog [name=group]','');pg.click('dialog button[type=submit]')
    ck('o‘quvchi: guruh bo‘sh -> xato',pg.inner_text('dialog [data-err]')=='Guruhni kiriting.')
    pg.fill('dialog [name=group]','A123');pg.fill('dialog [name=module]','  ');pg.click('dialog button[type=submit]')
    ck('o‘quvchi: modul bo‘sh -> xato',pg.inner_text('dialog [data-err]')=='O‘tiladigan modulni kiriting.')
    pg.fill('dialog [name=module]','Module 4');pg.click('dialog button[type=submit]');pg.wait_for_timeout(200)
    call=pg.evaluate("()=>SRV.calls[0]")
    ck('o‘quvchi: server chaqiruvi to‘g‘ri',call and call[0]=='book' and call[1]['sup']=='S1' and call[1]['date']=='2026-12-22' and call[1]['slots']==['14:00'],str(call))
    ck('o‘quvchi: dialog yopildi, “Band qilindi” toast',pg.locator('dialog').count()==0 and any('Band qilindi' in t for t in pg.evaluate("()=>window.TOASTS||[]")))
    ck('o‘quvchi: ro‘yxatda mening bandlarim',pg.locator('.sbk-row').count()==2,str(pg.locator('.sbk-row').count()))
    # oldindan ko'pi bilan 4 kun
    pg.evaluate("()=>{['2026-12-23','2026-12-24'].forEach(d=>SRV.board.items.push({sup:'S1',date:d,time:'14:00',id:'x'+d,mine:true,name:'Men',group:'A1',module:'M'}));INST.refresh()}");pg.wait_for_timeout(100)
    pg.click('.sbk-day >> nth=6');pg.click('.sbk-s.free >> nth=0')
    ck('o‘quvchi: 4 kundan oshmaydi',pg.locator('.sbk-s.sel').count()==0 and any('4 kunga' in t for t in pg.evaluate("()=>window.TOASTS||[]")),str(pg.evaluate("()=>window.TOASTS")))
    # server xatosi (16:00 band) ko'rsatiladi
    pg.evaluate("()=>{window.TOASTS=[]}")
    # bekor qilish
    pg.click('.sbk-row [data-sbk=cancel] >> nth=0');pg.wait_for_selector('dialog.sbk-dlg')
    pg.click('dialog [data-del]');ck('o‘quvchi: bekor qilish tasdiq so‘raydi',pg.evaluate("()=>SRV.calls.filter(c=>c[0]==='cancel').length")==0)
    pg.click('dialog [data-del]');pg.wait_for_timeout(200)
    ck('o‘quvchi: bekor qilindi',pg.evaluate("()=>SRV.calls.filter(c=>c[0]==='cancel').length")==1 and pg.locator('dialog').count()==0)
    ck('o‘quvchi: xato yo‘q',not errs,str(errs));ctx.close()

    # ---------- 2) o'tgan vaqt: bugun 10:00 da 09:00 / 09:30 / 10:00 o'tgan
    ctx,pg,errs=page_for(br,'2026-12-21T09:40:00+05:00')
    pg.evaluate("""()=>{const days=[];for(let i=0;i<7;i++){const d=new Date(Date.UTC(2026,11,21+i,12)).toISOString().slice(0,10);days.push({date:d,dow:new Date(d+'T12:00:00Z').getUTCDay(),slots:{S2:['09:00','09:30','10:00','10:30']}})}
      const B={now:'2026-12-21T09:40',supporters:[{id:'S2',name:'Ziyada',branch:'26'}],days,items:[]};
      window.INST=SupBook.mount(document.getElementById('host'),{mode:'student',load:async()=>JSON.parse(JSON.stringify(B)),book:async()=>B,cancel:async()=>B})}""")
    pg.wait_for_selector('.sbk-s')
    st=pg.evaluate("()=>[...document.querySelectorAll('.sbk-s')].map(b=>b.className+'|'+b.disabled)")
    ck('o‘tgan slotlar o‘chirilgan, kelajak bo‘sh',all('past' in x and x.endswith('true') for x in st[:2]) and 'free' in st[2] and 'free' in st[3],str(st))
    ck('xato yo‘q',not errs,str(errs));ctx.close()

    # ---------- 3) SUPPORTER REJIMI (localProvider)
    ctx,pg,errs=page_for(br)
    pg.evaluate("""()=>{
      const pad=n=>String(n).padStart(2,'0'),addDays=(iso,n)=>{const d=new Date(iso+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)},wd=iso=>new Date(iso+'T12:00:00Z').getUTCDay();
      window.TOASTS=[];
      const prov=SupBook.localProvider({me:{id:'S1',name:'Shaxnaz supporter',branch:'26-mikrorayon'},now:()=>({date:'2026-12-19',iso:'2026-12-19T10:00'}),addDays,wd,
        sched:(id,d)=>({days:[1,2,3,4,5,6],s1:'',e1:'',s2:'14:00',e2:'19:00'}),holidays:()=>['2026-12-23']});
      window.PROV=prov;
      window.INST=SupBook.mount(document.getElementById('host'),Object.assign({mode:'supporter',accent:'#c8102e',toast:m=>window.TOASTS.push(m)},prov))}""")
    pg.wait_for_selector('.sbk-day')
    ck('supporter: supporter tanlash tugmasi yo‘q (bitta)',pg.locator('.sbk-sup').count()==0 and 'Shaxnaz' in pg.inner_text('.sbk-one'))
    ck('supporter: bugun (Shanba 19-dek) 14:00–17:30 = 8 slot',pg.locator('.sbk-s').count()==8)
    pg.click('.sbk-day >> nth=1');ck('supporter: Yakshanba — ish vaqti yo‘q xabari','ish vaqti yo‘q' in pg.inner_text('.sbk-empty'))
    pg.click('.sbk-day >> nth=4');ck('supporter: 23-dek bayram — ish vaqti yo‘q (Chor)','ish vaqti yo‘q' in pg.inner_text('.sbk-empty'),pg.inner_text('.sbk-day.on'))
    pg.click('.sbk-day >> nth=2')  # 21-dek Du
    ck('supporter: 21-dek 8 slot',pg.locator('.sbk-s').count()==8)
    # 1) o'quvchi formati
    pg.click('.sbk-s.free >> nth=0');pg.click('.sbk-s.free >> nth=1');pg.click('[data-sbk=book]');pg.wait_for_selector('dialog.sbk-dlg')
    ck('supporter: forma bo‘sh va segment bor',pg.locator('.sbk-seg').count()==1 and pg.eval_on_selector('dialog [name=name]','e=>e.value')=='')
    pg.click('dialog button[type=submit]');ck('supporter: bo‘sh forma -> ism xatosi',pg.inner_text('dialog [data-err]')=='Ism va familiyani kiriting.')
    pg.fill('dialog [name=name]','Karimov Anvar');pg.fill('dialog [name=group]','B105');pg.click('dialog button[type=submit]')
    ck('supporter: modulsiz -> xato',pg.inner_text('dialog [data-err]')=='O‘tiladigan modulni kiriting.')
    pg.fill('dialog [name=module]','Module 5');pg.click('dialog button[type=submit]');pg.wait_for_timeout(150)
    ls=pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionSupBookingsV1'))")
    it=ls['items']
    ck('supporter: 2 ta yozuv saqlandi (14:00, 15:00)',len(it)==2 and [x['time'] for x in sorted(it,key=lambda x:x['time'])]==['14:00','15:00'] and all(x['kind']=='student' and x['by']=='supporter' and x['sup']=='S1' and x['name']=='Karimov Anvar' and x['group']=='B105' and x['module']=='Module 5' and x['note']=='' for x in it),str(it))
    ck('supporter: katakda ism ko‘rinadi','Karimov Anvar' in pg.inner_text('.sbk-grid'))
    ck('supporter: kun ro‘yxatida ism, guruh, modul','B105 · Module 5' in pg.inner_text('.sbk-list'))
    # 2) faqat izoh
    pg.click('.sbk-s.free >> nth=0');pg.click('[data-sbk=book]');pg.wait_for_selector('dialog.sbk-dlg');pg.click('dialog .sbk-seg button[data-k=note]')
    ck('supporter: «Faqat izoh» rejimida ism/guruh/modul maydoni yashirin',pg.is_hidden('dialog [data-pane=student]') and pg.is_visible('dialog [name=note]'))
    pg.click('dialog button[type=submit]');ck('supporter: izohsiz -> xato',pg.inner_text('dialog [data-err]')=='Izohni kiriting.')
    pg.click('dialog [data-chip=Tanaffus]');pg.click('dialog button[type=submit]');pg.wait_for_timeout(150)
    it=pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionSupBookingsV1')).items")
    nn=[x for x in it if x['kind']=='note']
    ck('supporter: faqat izoh yozuvi (ism/guruh/modul bo‘sh)',len(nn)==1 and nn[0]['note']=='Tanaffus' and nn[0]['name']=='' and nn[0]['group']=='' and nn[0]['module']=='',str(nn))
    ck('supporter: izoh katagi sariq «📝 Tanaffus»',pg.locator('.sbk-s.note').count()==1 and '📝 Tanaffus' in pg.inner_text('.sbk-s.note'))
    # 3) o'quvchi formatida izoh bilan ham
    pg.click('.sbk-s.free >> nth=0');pg.click('[data-sbk=book]');pg.wait_for_selector('dialog.sbk-dlg')
    pg.fill('dialog [name=name]','Rahimova Dilfuza');pg.fill('dialog [name=group]','A208');pg.fill('dialog [name=module]','Module 2');pg.fill('dialog [name=note]','Speaking tayyorlash');pg.click('dialog button[type=submit]');pg.wait_for_timeout(150)
    it=pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionSupBookingsV1')).items")
    ck('supporter: izohli o‘quvchi bandi',any(x['name']=='Rahimova Dilfuza' and x['note']=='Speaking tayyorlash' for x in it))
    # 4) band slotni bosish -> detail va bekor
    pg.click('.sbk-s.busy >> nth=0');pg.wait_for_selector('dialog.sbk-dlg')
    ck('supporter: detail oynasi ma’lumotlar bilan','Karimov Anvar' in pg.inner_text('dialog') and 'B105' in pg.inner_text('dialog'))
    pg.click('dialog [data-del]');pg.click('dialog [data-del]');pg.wait_for_timeout(150)
    it=pg.evaluate("()=>JSON.parse(localStorage.getItem('newActionSupBookingsV1')).items")
    ck('supporter: bekor qilindi (3 ta qoldi)',len(it)==3 and not any(x['time']=='14:00' and x['name']=='Karimov Anvar' for x in it),str(it))
    # 5) takror (boshqa qurilma allaqachon band qilgan): to'g'ridan-to'g'ri LS ga qo'shamiz, keyin supporter shu vaqtni band qilmoqchi
    pg.evaluate("()=>{const k='newActionSupBookingsV1',v=JSON.parse(localStorage.getItem(k));v.items.push({id:'zz1',sup:'S1',date:'2026-12-21',time:'17:30',kind:'student',name:'O‘quvchi X',group:'G',module:'M',note:'',by:'student',pid:'7',at:'2026-12-19T09:00:00'});localStorage.setItem(k,JSON.stringify(v));window.dispatchEvent(new Event('newaction:supbook-updated'))}")
    pg.wait_for_timeout(200)
    ck('supporter: o‘quvchi yozilgani avtomatik ko‘rinadi (17:30)','O‘quvchi X' in pg.inner_text('.sbk-grid'))
    ck('supporter: o‘quvchi o‘zi yozilgan belgisi','o‘quvchi o‘zi yozilgan' in pg.inner_text('.sbk-list'))
    r=pg.evaluate("async()=>{try{await PROV.book({sup:'S1',date:'2026-12-21',slots:['17:30'],kind:'note',note:'x'});return 'NO_ERR'}catch(e){return e.message}}")
    ck('supporter: band vaqtga qayta yozish rad etiladi',r.startswith('Bu vaqt band'),r)
    r=pg.evaluate("async()=>{try{await PROV.book({sup:'S1',date:'2026-12-21',slots:['09:00'],kind:'note',note:'x'});return 'NO_ERR'}catch(e){return e.message}}")
    ck('supporter: ish vaqtidan tashqari rad etiladi',r.startswith('Tanlangan vaqt ish vaqtiga'),r)
    r=pg.evaluate("async()=>{try{await PROV.book({sup:'S1',date:'2026-12-19',slots:['14:00'],kind:'note',note:'x'});return 'NO_ERR'}catch(e){return e.message}}")
    ck('supporter: bugun 10:00 da 14:00 kelajak — ruxsat',r=='NO_ERR' or r=='[object Object]',r)
    # takror yozuv: bir xil slotda ikkita (sinxronlash natijasi) -> ogohlantirish
    pg.evaluate("()=>{const k='newActionSupBookingsV1',v=JSON.parse(localStorage.getItem(k));v.items.push({id:'zz2',sup:'S1',date:'2026-12-21',time:'17:30',kind:'student',name:'Boshqa',group:'G',module:'M',note:'',by:'supporter',at:'2026-12-19T09:30:00'});localStorage.setItem(k,JSON.stringify(v));window.dispatchEvent(new Event('newaction:supbook-updated'))}")
    pg.wait_for_timeout(200)
    ck('supporter: takror band qizil belgi',pg.locator('.sbk-s.dup').count()==1 and 'O‘quvchi X' in pg.inner_text('.sbk-s.dup'),pg.inner_text('.sbk-s.dup') if pg.locator('.sbk-s.dup').count() else '')
    c=pg.evaluate("()=>[PROV.count('2026-12-21'),PROV.upcoming(2).length]")
    ck('supporter: count/upcoming',c[0]>=4 and c[1]==2,str(c))
    ck('supporter: xato yo‘q',not errs,str(errs));ctx.close()
    br.close()
print('FAILS:',fails);sys.exit(1 if fails else 0)
