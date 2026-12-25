/* NEW ACTION: Supporter qabul grafigi (30 daqiqalik slotlar).
   Bir xil ko'rinish: supporter paneli (supporter.html) va Ingliz tili o'quvchi paneli (student.html).
   - SupBook.mount(root,cfg)      : grafik (supporter tanlash, kun, slotlar, band qilish/bekor qilish)
   - SupBook.localProvider(opts)  : supporter uchun ma'lumot (localStorage `newActionSupBookingsV1`, xodimlar sinxronlashi bilan)
   - SupBook.openStudent(opts)    : o'quvchi uchun oyna (server funksiyalari: student_sup_board/book/cancel)
   - SupBook.slotsFromSched(sc)   : ish vaqtidan slotlar (server `app_private.sup_slots` bilan bir xil qoida)
   Server qoidalari (o'quvchi uchun) supabase `tools/sql/2026-12-supporter-booking.sql` da. */
(function(){
 'use strict';
 var KEY='newActionSupBookingsV1',MAXSTU=4;/* o'quvchi: bir kunda 1 ta, oldindan ko'pi bilan 4 kun */
 var pad=function(n){return String(n).padStart(2,'0')};
 var esc=function(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
 var MON=['Yan','Fev','Mar','Apr','May','Iyn','Iyl','Avg','Sen','Okt','Noy','Dek'],WD=['Yak','Du','Se','Chor','Pay','Ju','Sha'];
 var tm=function(s){var m=/^([01]?\d|2[0-3]):([0-5]\d)$/.exec(String(s==null?'':s));return m?Number(m[1])*60+Number(m[2]):null};
 var fmt=function(t){return pad(Math.floor(t/60))+':'+pad(t%60)};
 var plus30=function(t){return fmt(tm(t)+30)};
 /* ish vaqti -> 30 daqiqalik boshlanish vaqtlari (soatning :00/:30 chegarasiga tekislanadi); oxirgi vaqt: 1-mahal 12:00, 2-mahal 17:30 (Dilmurod, 2026-12-23) */
 function slotsFromSched(sc){sc=sc||{};var out={};[[sc.s1,sc.e1],[sc.s2,sc.e2]].forEach(function(p,i){var A=tm(p[0]),B=tm(p[1]);if(A==null||B==null)return;var t=Math.ceil(A/30)*30,E=Math.min(Math.floor(B/30)*30,i===0&&t<=720?750:1080);for(;t+30<=E;t+=30)out[fmt(t)]=1});return Object.keys(out).sort()}
 var dparts=function(iso){var p=String(iso).split('-');return{y:+p[0],m:+p[1],d:+p[2]}};
 var dow=function(iso){var p=dparts(iso);return new Date(Date.UTC(p.y,p.m-1,p.d,12)).getUTCDay()};
 var dshort=function(iso){var p=dparts(iso);return p.d+' '+MON[p.m-1]};
 var dlong=function(iso){var p=dparts(iso);return WD[dow(iso)]+', '+p.d+' '+MON[p.m-1]};
 var nowKey=function(b){/* board.now + o'tgan vaqt */var base=new Date(b.now+':00Z').getTime()+(Date.now()-b._at);return new Date(base).toISOString().slice(0,16)};
 var CSS='.sbk{--sbk-acc:#751d35;display:grid;gap:12px;color:var(--ink,#16233b);font-size:14px}.sbk *{box-sizing:border-box}'
 +'.sbk button{font:inherit;color:inherit;cursor:pointer}.sbk-sups,.sbk-days{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px;scrollbar-width:thin}'
 +'.sbk-sup{flex:0 0 auto;border:1px solid var(--line,#dfe6f1);background:var(--card,#fff);border-radius:12px;padding:8px 12px;text-align:left;display:grid;gap:1px}.sbk-sup small{color:var(--mut,#64748b);font-size:11px}.sbk-sup.on{border-color:var(--sbk-acc);box-shadow:0 0 0 2px color-mix(in srgb,var(--sbk-acc) 25%,transparent)}'
 +'.sbk-one{display:flex;align-items:center;gap:8px;font-weight:700}.sbk-one small{font-weight:500;color:var(--mut,#64748b)}'
 +'.sbk-day{flex:0 0 auto;min-width:76px;border:1px solid var(--line,#dfe6f1);background:var(--card,#fff);border-radius:12px;padding:7px 8px;text-align:center;display:grid;gap:1px}.sbk-day b{font-size:13px}.sbk-day span{font-size:11px;color:var(--mut,#64748b)}.sbk-day em{font-style:normal;font-size:10px;font-weight:700;color:#0e8f5b}'
 +'.sbk-day.full em{color:#c2410c}.sbk-day.off{opacity:.55}.sbk-day.off em{color:var(--mut,#64748b)}.sbk-day.on{background:var(--sbk-acc);border-color:var(--sbk-acc);color:#fff}.sbk-day.on span,.sbk-day.on em{color:#fff}'
 +'.sbk-leg{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:11px;color:var(--mut,#64748b)}.sbk-leg i{display:inline-block;width:11px;height:11px;border-radius:4px;margin-right:5px;vertical-align:-1px;border:1px solid}'
 +'.sbk-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(98px,1fr));gap:8px}'
 +'.sbk-s{border:1px solid;border-radius:12px;padding:9px 6px;display:grid;gap:2px;text-align:center;min-height:56px;align-content:center;background:var(--card,#fff);min-width:0}.sbk-s b{font-size:15px}.sbk-s small{font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:block}'
 +'.sbk-s.free{background:rgba(22,160,106,.12);border-color:rgba(22,160,106,.5);color:inherit}.sbk-s.free small{color:#0e8f5b;font-weight:700}'
 +'.sbk-s.sel{background:var(--sbk-acc);border-color:var(--sbk-acc);color:#fff}.sbk-s.sel small{color:#fff}'
 +'.sbk-s.busy{background:rgba(127,140,160,.16);border-color:rgba(127,140,160,.45)}.sbk-s.busy small{color:var(--mut,#64748b)}'
 +'.sbk-s.mine{background:rgba(47,107,255,.14);border-color:rgba(47,107,255,.6)}.sbk-s.mine small{color:#2f6bff;font-weight:700}'
 +'.sbk-s.note{background:rgba(229,154,20,.14);border-color:rgba(229,154,20,.55)}.sbk-s.note small{color:#a76a05}'
 +'.sbk-s.dup{border-color:#d6334f;box-shadow:0 0 0 2px rgba(214,51,79,.25)}.sbk-s.past{opacity:.38;cursor:default}'
 +'.sbk-bar{position:sticky;bottom:var(--sbk-bar-b,0px);z-index:3;display:flex;gap:10px;align-items:center;justify-content:space-between;background:var(--card,#fff);border:1px solid var(--line,#dfe6f1);border-radius:14px;padding:10px 12px;box-shadow:0 -6px 18px rgba(15,23,42,.08)}.sbk-bar span{font-size:13px;color:var(--mut,#64748b)}.sbk-bar b{color:var(--ink,#16233b)}'
 +'.sbk-btn{border:1px solid var(--line,#dfe6f1);background:var(--card,#fff);border-radius:11px;padding:9px 14px;font-weight:700}.sbk-btn.p{background:var(--sbk-acc);border-color:var(--sbk-acc);color:#fff}.sbk-btn.d{border-color:#d6334f;color:#d6334f}.sbk-btn[disabled]{opacity:.5;cursor:default}'
 +'.sbk-empty{border:1px dashed var(--line,#dfe6f1);border-radius:12px;padding:16px;text-align:center;color:var(--mut,#64748b)}'
 +'.sbk h4{margin:4px 0 0;font-size:14px}.sbk-list{display:grid;gap:8px}.sbk-row{display:flex;gap:10px;align-items:center;justify-content:space-between;border:1px solid var(--line,#dfe6f1);background:var(--card,#fff);border-radius:12px;padding:9px 11px}.sbk-row div{min-width:0}.sbk-row .sbk-btn{flex:none;white-space:nowrap}.sbk-row b{display:block}.sbk-row small{display:block;color:var(--mut,#64748b);font-size:12px;overflow-wrap:anywhere}'
 +'.sbk-load{padding:22px;text-align:center;color:var(--mut,#64748b)}.sbk-err{color:#d6334f;font-weight:600;font-size:13px}'
 +'.sbk-dlg{border:0;border-radius:18px;padding:0;width:min(460px,calc(100vw - 20px));max-height:92vh;background:var(--card,#fff);color:var(--ink,#16233b);box-shadow:0 24px 70px rgba(15,23,42,.35);overflow:auto}.sbk-dlg::backdrop{background:rgba(15,23,42,.5)}'
 +'.sbk-dlg>form,.sbk-dlg>div{padding:16px 18px 18px;display:grid;gap:12px}.sbk-dlg h3{margin:0;font-size:17px}.sbk-dlg .sbk-sub{color:var(--mut,#64748b);font-size:13px;margin:0}'
 +'.sbk-dlg label{display:grid;gap:5px;font-size:12px;font-weight:700;color:var(--mut,#64748b)}.sbk-dlg label i{color:#d6334f;font-style:normal}.sbk-dlg input,.sbk-dlg textarea{font:inherit;color:var(--ink,#16233b);background:var(--card,#fff);border:1px solid var(--line,#cdd8ea);border-radius:10px;padding:10px;font-weight:400;width:100%}.sbk-dlg textarea{min-height:70px;resize:vertical}'
 +'.sbk-seg{display:grid;grid-template-columns:1fr 1fr;border:1px solid var(--line,#dfe6f1);border-radius:11px;overflow:hidden}.sbk-seg button{border:0;background:transparent;padding:9px;font-weight:700}.sbk-seg button.on{background:var(--sbk-acc);color:#fff}'
 +'.sbk-chips{display:flex;gap:6px;flex-wrap:wrap}.sbk-chips button{border:1px solid var(--line,#dfe6f1);background:var(--card,#fff);border-radius:999px;padding:5px 11px;font-size:12px}'
 +'.sbk-act{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}.sbk-pane{display:grid;gap:10px}.sbk [hidden],.sbk-dlg [hidden]{display:none!important}'
 +'.sbk-modal{border:0;padding:0;width:min(560px,100vw);height:min(92vh,760px);max-height:100vh;border-radius:20px;background:var(--bg,#eef3fb);color:var(--ink,#16233b);box-shadow:0 24px 70px rgba(15,23,42,.4);overflow:hidden}.sbk-modal::backdrop{background:rgba(15,23,42,.55)}'
 +'.sbk-modal>div{display:flex;flex-direction:column;height:100%}.sbk-mh{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:14px 16px;background:var(--card,#fff);border-bottom:1px solid var(--line,#dfe6f1)}.sbk-mh h3{margin:0;font-size:17px}.sbk-mh button{border:0;background:rgba(127,140,160,.18);border-radius:10px;width:36px;height:36px;font-size:20px;line-height:1}'
 +'.sbk-mb{padding:14px 16px 20px;overflow:auto;flex:1}@media(max-width:560px){.sbk-modal{width:100vw;height:100vh;max-height:100vh;border-radius:0}}';
 var cssDone=false;function css(){if(cssDone)return;cssDone=true;var s=document.createElement('style');s.id='sbk-css';s.textContent=CSS;document.head.appendChild(s)}

 function mkDialog(cls,html){var d=document.createElement('dialog');d.className=cls;d.innerHTML=html;document.body.appendChild(d);d.addEventListener('click',function(e){if(e.target===d)d.close()});d.addEventListener('close',function(){d.remove()});
  d.querySelectorAll('[data-x]').forEach(function(b){b.addEventListener('click',function(){d.close()})});d.showModal();return d}

 /* ------------------------------------------------------------------ grafik */
 function mount(root,cfg){
  css();cfg=cfg||{};var mode=cfg.mode==='student'?'student':'supporter',board=null,selSup=null,selDate=null,sel={},loading=true,err='',alive=true,timer=null,busy=false,lastSig='',unsub=null;
  root.classList.add('sbk');if(cfg.accent)root.style.setProperty('--sbk-acc',cfg.accent);
  var toast=function(m){try{(cfg.toast||function(){})(m)}catch(e){}};
  function items(){return board?board.items:[]}
  function supOf(id){return(board.supporters||[]).find(function(s){return s.id===id})||null}
  function dayOf(date){return(board.days||[]).find(function(d){return d.date===date})||null}
  function slotsOf(date,sup){var d=dayOf(date);return d&&d.slots&&d.slots[sup]?d.slots[sup]:[]}
  function isPast(date,time){return date+'T'+time<=nowKey(board)}
  function atOf(x){return String(x.at||'')}
  /* (sup|date|time) -> band yozuvlari; birinchi (eng erta) egasi, qolganlari takror */
  function index(){var m={};items().forEach(function(x){var k=x.sup+'|'+x.date+'|'+x.time;(m[k]=m[k]||[]).push(x)});Object.keys(m).forEach(function(k){m[k].sort(function(a,b){return atOf(a).localeCompare(atOf(b))})});return m}
  function myActive(){return items().filter(function(x){return x.mine&&!isPast(x.date,x.time)})}
  function setBoard(b){board=b;board._at=Date.now();if(!selSup||!supOf(selSup))selSup=(b.supporters[0]||{}).id||null;if(!selDate||!dayOf(selDate))selDate=(b.days[0]||{}).date||null;
   /* tanlangan lekin band bo'lib qolgan yoki o'tib ketgan slotlar olib tashlanadi */var ix=index();Object.keys(sel).forEach(function(k){var p=k.split('|');if(p[0]!==selSup||(ix[k]&&ix[k].length)||isPast(p[1],p[2])||slotsOf(p[1],p[0]).indexOf(p[2])<0)delete sel[k]})}
  async function refresh(quiet){if(busy)return;try{var b=await cfg.load();if(!alive)return;var sg=JSON.stringify([b.now,b.supporters,b.days,b.items]);if(quiet&&board&&sg===lastSig&&!err)return;lastSig=sg;err='';setBoard(b)}catch(e){err=(e&&e.message)||'Ulanib bo‘lmadi';if(!board){loading=false;draw();return}}loading=false;draw()}
  function selList(){return Object.keys(sel).filter(function(k){var p=k.split('|');return p[0]===selSup&&p[1]===selDate}).map(function(k){return k.split('|')[2]}).sort()}
  function selAll(){return Object.keys(sel).map(function(k){var p=k.split('|');return{sup:p[0],date:p[1],time:p[2]}})}

  function draw(){
   if(!alive)return;
   if(loading){root.innerHTML='<div class="sbk-load">Yuklanmoqda…</div>';return}
   if(!board){root.innerHTML='<div class="sbk-empty"><p class="sbk-err">'+esc(err||'Ulanib bo‘lmadi')+'</p><button type="button" class="sbk-btn" data-sbk="retry">Qayta urinish</button></div>';return}
   if(!board.supporters.length){root.innerHTML='<div class="sbk-empty">'+(mode==='student'?'Sizning filialingizda hozircha supporter yo‘q yoki guruhga biriktirilmagansiz.':'Supporter topilmadi.')+'</div>';return}
   var ix=index(),sup=supOf(selSup),slots=slotsOf(selDate,selSup),h='';
   if(board.supporters.length>1)h+='<div class="sbk-sups" role="tablist" aria-label="Supporter">'+board.supporters.map(function(s){return'<button type="button" class="sbk-sup'+(s.id===selSup?' on':'')+'" data-sbk="sup" data-id="'+esc(s.id)+'"><b>'+esc(s.name)+'</b><small>'+esc(s.branch||'')+'</small></button>'}).join('')+'</div>';
   else h+='<div class="sbk-one">🎧 '+esc(sup.name)+' <small>'+esc(sup.branch||'')+'</small></div>';
   h+='<div class="sbk-days" role="tablist" aria-label="Kun">'+board.days.map(function(d,i){var sl=slotsOf(d.date,selSup),free=sl.filter(function(t){return!isPast(d.date,t)&&!(ix[selSup+'|'+d.date+'|'+t]||[]).length}).length,
     lab=i===0?'Bugun':i===1?'Ertaga':WD[d.dow];
     return'<button type="button" class="sbk-day'+(d.date===selDate?' on':'')+(!sl.length?' off':'')+(sl.length&&!free?' full':'')+'" data-sbk="day" data-d="'+esc(d.date)+'"><b>'+esc(lab)+'</b><span>'+esc(dshort(d.date))+'</span><em>'+(!sl.length?'dam olish':free?free+' bo‘sh':'to‘la')+'</em></button>'}).join('')+'</div>';
   h+='<div class="sbk-leg"><span><i style="background:rgba(22,160,106,.2);border-color:rgba(22,160,106,.6)"></i>Bo‘sh</span><span><i style="background:rgba(127,140,160,.25);border-color:rgba(127,140,160,.6)"></i>Band</span>'+(mode==='student'?'<span><i style="background:rgba(47,107,255,.25);border-color:rgba(47,107,255,.7)"></i>Siz yozilgansiz</span>':'<span><i style="background:rgba(229,154,20,.25);border-color:rgba(229,154,20,.7)"></i>Izoh bilan band</span>')+'</div>';
   if(!slots.length)h+='<div class="sbk-empty">Bu kuni supporterning ish vaqti yo‘q. Boshqa kunni tanlang.</div>';
   else h+='<div class="sbk-grid">'+slots.map(function(t){var k=selSup+'|'+selDate+'|'+t,l=ix[k]||[],x=l[0],past=isPast(selDate,t),cls='free',sm='Bo‘sh';
     if(x){if(mode==='student'){cls=x.mine?'mine':'busy';sm=x.mine?'Siz ✓':'Band'}else{cls=x.kind==='note'?'note':'busy';sm=x.kind==='note'?'📝 '+(x.note||'Izoh'):(x.name||'Band');if(l.length>1){cls+=' dup';sm='⚠ '+sm}}}
     else if(sel[k]){cls='sel';sm='Tanlandi ✓'}
     if(past)cls+=' past';
     return'<button type="button" class="sbk-s '+cls+'" data-sbk="slot" data-t="'+t+'" aria-label="'+t+' – '+plus30(t)+'"'+(past&&!x?' disabled':'')+'><b>'+t+'</b><small>'+esc(sm)+'</small></button>'}).join('')+'</div>';
   var ls=selList();
   if(ls.length)h+='<div class="sbk-bar"><span><b>'+ls.length+' ta vaqt</b> · '+ls.map(function(t){return t}).join(', ')+'</span><button type="button" class="sbk-btn p" data-sbk="book">Band qilish</button></div>';
   else if(slots.length)h+='<p class="sbk-leg" style="margin:0">'+(mode==='student'?'Bo‘sh vaqtni bosib tanlang. Bir kunda faqat bitta yarim soatlik vaqt olish mumkin.':'Bo‘sh vaqtni bosib tanlang (bir nechtasini tanlash mumkin).')+'</p>';
   if(mode==='student'){var mine=myActive().sort(function(a,b){return(a.date+a.time).localeCompare(b.date+b.time)});
    h+='<h4>Mening bandlarim</h4>'+(mine.length?'<div class="sbk-list">'+mine.map(function(x){var s=supOf(x.sup);return'<div class="sbk-row"><div><b>'+esc(dshort(x.date))+' · '+x.time+'–'+plus30(x.time)+'</b><small>'+esc(s?s.name:'Supporter')+' · '+esc(x.module||'')+(x.note?' · '+esc(x.note):'')+'</small></div><button type="button" class="sbk-btn d" data-sbk="cancel" data-id="'+esc(x.id)+'">Bekor qilish</button></div>'}).join('')+'</div>':'<p class="sbk-leg" style="margin:0">Hozircha band qilingan vaqtingiz yo‘q. Bir kunda bitta yarim soat, oldindan ko‘pi bilan '+MAXSTU+' kunga yozilish mumkin.</p>')}
   else{var day=items().filter(function(x){return x.date===selDate&&x.sup===selSup}).sort(function(a,b){return a.time.localeCompare(b.time)});
    if(day.length)h+='<h4>'+esc(dlong(selDate))+' · bandlar ('+day.length+')</h4><div class="sbk-list">'+day.map(function(x){return'<div class="sbk-row"><div><b>'+x.time+'–'+plus30(x.time)+' · '+(x.kind==='note'?'📝 Izoh':esc(x.name||''))+'</b><small>'+(x.kind==='note'?esc(x.note||''):esc((x.group||'')+' · '+(x.module||'')+(x.note?' · '+x.note:'')))+(x.by==='student'?' · o‘quvchi o‘zi yozilgan':'')+'</small></div><button type="button" class="sbk-btn d" data-sbk="cancel" data-id="'+esc(x.id)+'">Bekor</button></div>'}).join('')+'</div>'}
   if(err)h+='<p class="sbk-err">'+esc(err)+'</p>';
   var sc=root.closest('.sbk-mb'),top=sc?sc.scrollTop:0,wy=window.scrollY;root.innerHTML=h;if(sc)sc.scrollTop=top;else if(window.scrollY!==wy)window.scrollTo(0,wy);
  }

  function toggle(t){
   var k=selSup+'|'+selDate+'|'+t;
   if(sel[k]){delete sel[k];draw();return}
   if(mode==='student'){if(items().some(function(x){return x.mine&&x.date===selDate})){toast('Siz bu kunga allaqachon yozilgansiz. Bir kunda faqat bitta yarim soatlik vaqt olish mumkin.');return}sel={}}
   var cap=mode==='student'?MAXSTU-myActive().length:16;
   if(selAll().length>=cap){toast(mode==='student'?'Siz '+MAXSTU+' kunga yozilgansiz. Yangisini olish uchun avval birini bekor qiling.':'Bir vaqtda ko‘pi bilan 16 ta vaqt tanlash mumkin.');return}
   sel[k]=1;draw()}

  function bookDialog(){
   var ls=selList(),sup=supOf(selSup),kind='student',d=cfg.defaults||{};
   var dlg=mkDialog('sbk-dlg','<form novalidate><div style="display:grid;gap:4px"><h3>Band qilish</h3><p class="sbk-sub">'+esc(sup.name)+' · '+esc(dlong(selDate))+' · '+esc(ls.join(', '))+'</p></div>'
    +(mode==='supporter'?'<div class="sbk-seg"><button type="button" data-k="student" class="on">O‘quvchi</button><button type="button" data-k="note">Faqat izoh</button></div>':'')
    +'<div data-pane="student" class="sbk-pane"><label>Ism familiya <i>*</i><input name="name" maxlength="80" autocomplete="name" value="'+esc(d.name||'')+'" placeholder="Masalan: Aliyev Vali"></label><label>Guruh <i>*</i><input name="group" maxlength="60" value="'+esc(d.group||'')+'" placeholder="Masalan: A123"></label><label>O‘tiladigan modul <i>*</i><input name="module" maxlength="60" value="'+esc(d.module||'')+'" placeholder="Masalan: Module 3"></label></div>'
    +'<label><span data-notelab>Izoh (ixtiyoriy)</span><textarea name="note" maxlength="300" placeholder="Qo‘shimcha ma’lumot"></textarea></label>'
    +'<div data-pane="note" hidden class="sbk-chips">'+['Tanaffus','Yig‘ilish','Boshqa ish'].map(function(c){return'<button type="button" data-chip="'+esc(c)+'">'+esc(c)+'</button>'}).join('')+'</div>'
    +'<p class="sbk-err" data-err></p><div class="sbk-act"><button type="button" class="sbk-btn" data-x>Bekor</button><button type="submit" class="sbk-btn p">Band qilish</button></div></form>');
   var f=dlg.querySelector('form'),eE=dlg.querySelector('[data-err]');
   function setKind(k){kind=k;dlg.querySelectorAll('.sbk-seg button').forEach(function(b){b.classList.toggle('on',b.dataset.k===k)});dlg.querySelector('[data-pane=student]').hidden=k==='note';dlg.querySelector('[data-pane=note]').hidden=k!=='note';dlg.querySelector('[data-notelab]').innerHTML=k==='note'?'Izoh <i>*</i>':'Izoh (ixtiyoriy)';eE.textContent=''}
   dlg.querySelectorAll('.sbk-seg button').forEach(function(b){b.onclick=function(){setKind(b.dataset.k)}});
   dlg.querySelectorAll('[data-chip]').forEach(function(b){b.onclick=function(){f.elements.note.value=b.dataset.chip}});
   f.onsubmit=async function(e){e.preventDefault();var E=f.elements,v={name:E.name.value.trim(),group:E.group.value.trim(),module:E.module.value.trim(),note:E.note.value.trim()};
    if(kind==='student'){if(!v.name){eE.textContent='Ism va familiyani kiriting.';E.name.focus();return}if(!v.group){eE.textContent='Guruhni kiriting.';E.group.focus();return}if(!v.module){eE.textContent='O‘tiladigan modulni kiriting.';E.module.focus();return}}
    else if(!v.note){eE.textContent='Izohni kiriting.';E.note.focus();return}
    var btn=f.querySelector('button[type=submit]');btn.disabled=true;btn.textContent='Saqlanmoqda…';eE.textContent='';busy=true;
    try{var b=await cfg.book({sup:selSup,date:selDate,slots:ls.slice(),kind:kind,name:kind==='note'?'':v.name,group:kind==='note'?'':v.group,module:kind==='note'?'':v.module,note:v.note});busy=false;ls.forEach(function(t){delete sel[selSup+'|'+selDate+'|'+t]});setBoard(b);dlg.close();draw();toast('Band qilindi ✓')}
    catch(ex){busy=false;eE.textContent=(ex&&ex.message)||'Saqlab bo‘lmadi';btn.disabled=false;btn.textContent='Band qilish';refresh(true)}}
  }

  function detailDialog(x){
   var s=supOf(x.sup),canC=(mode==='supporter'||x.mine)&&!(mode==='student'&&isPast(x.date,x.time)),lines=[];
   if(x.kind==='note'&&mode==='supporter')lines.push(['Izoh',x.note||'—']);
   else{lines.push(['Ism familiya',x.name||'—'],['Guruh',x.group||'—'],['Modul',x.module||'—']);if(x.note)lines.push(['Izoh',x.note])}
   if(mode==='supporter')lines.push(['Kim band qilgan',x.by==='student'?'O‘quvchi o‘zi':'Supporter']);
   var dlg=mkDialog('sbk-dlg','<div><h3>'+esc(dshort(x.date))+' · '+x.time+'–'+plus30(x.time)+'</h3><p class="sbk-sub">'+esc(s?s.name:'')+'</p>'
    +'<div class="sbk-list">'+lines.map(function(l){return'<div class="sbk-row"><div><small>'+esc(l[0])+'</small><b style="overflow-wrap:anywhere">'+esc(l[1])+'</b></div></div>'}).join('')+'</div>'
    +'<p class="sbk-err" data-err></p><div class="sbk-act"><button type="button" class="sbk-btn" data-x>Yopish</button>'+(canC?'<button type="button" class="sbk-btn d" data-del>Bekor qilish</button>':'')+'</div></div>');
   var del=dlg.querySelector('[data-del]');if(del)del.onclick=function(){if(!del.dataset.sure){del.dataset.sure='1';del.textContent='Ha, bekor qilaman';return}doCancel(x.id,dlg,del)}
  }
  async function doCancel(id,dlg,btn){var eE=dlg&&dlg.querySelector('[data-err]');if(btn){btn.disabled=true}busy=true;
   try{var b=await cfg.cancel(items().find(function(x){return x.id===id})||{id:id});busy=false;setBoard(b);if(dlg)dlg.close();draw();toast('Band bekor qilindi')}
   catch(ex){busy=false;if(eE)eE.textContent=(ex&&ex.message)||'Bekor qilib bo‘lmadi';else toast((ex&&ex.message)||'Bekor qilib bo‘lmadi');if(btn){btn.disabled=false}refresh(true)}}

  function onClick(e){var b=e.target.closest('[data-sbk]');if(!b||!root.contains(b))return;var a=b.dataset.sbk;
   if(a==='retry'){loading=true;draw();refresh()}
   else if(a==='sup'){selSup=b.dataset.id;sel={};draw()}
   else if(a==='day'){selDate=b.dataset.d;sel={};draw()}
   else if(a==='slot'){var t=b.dataset.t,k=selSup+'|'+selDate+'|'+t,l=index()[k]||[],x=l[0];
    if(x){if(mode==='supporter'||x.mine)detailDialog(x);else toast('Bu vaqt band. Boshqa bo‘sh vaqtni tanlang.');return}
    if(isPast(selDate,t))return;toggle(t)}
   else if(a==='book'){if(selList().length)bookDialog()}
   else if(a==='cancel'){var it=items().find(function(x){return x.id===b.dataset.id});if(it)detailDialog(it)}}
  root.addEventListener('click',onClick);
  if(cfg.subscribe)unsub=cfg.subscribe(function(){if(alive&&!busy)refresh(true)});
  if(cfg.poll)timer=setInterval(function(){if(alive&&!busy&&!document.hidden)refresh(true)},cfg.poll);
  draw();refresh();
  return{refresh:refresh,destroy:function(){alive=false;clearInterval(timer);root.removeEventListener('click',onClick);if(typeof unsub==='function')unsub()}};
 }

 /* ------------------------------------------------------------------ supporter: mahalliy ma'lumot (xodimlar sinxronlashi bilan) */
 function localProvider(o){
  var rd=function(){try{var v=JSON.parse(localStorage.getItem(KEY)||'null');return v&&Array.isArray(v.items)?v:{items:[]}}catch(e){return{items:[]}}};
  function board(){var n=o.now(),days=[],me=o.me;for(var i=0;i<7;i++){var date=o.addDays(n.date,i),sc=o.sched(me.id,date)||{},w=o.wd(date),sl=[];if((sc.days||[]).indexOf(w)>=0&&(o.holidays()||[]).indexOf(date)<0)sl=slotsFromSched(sc);var s={};s[me.id]=sl;days.push({date:date,dow:w,slots:s})}
   var last=days[6].date;return{now:n.iso,supporters:[{id:me.id,name:me.name,branch:me.branch}],days:days,items:rd().items.filter(function(x){return x&&x.sup===me.id&&x.date>=n.date&&x.date<=last}).map(function(x){return Object.assign({},x)})}}
  var rid=function(){return'b'+Math.random().toString(36).slice(2,8)+Date.now().toString(36).slice(-4)};
  return{
   load:async function(){return board()},
   book:async function(r){var b=board(),day=b.days.find(function(d){return d.date===r.date}),cur=rd(),now=o.now().iso,add=[];
    if(!day)throw new Error('Sana noto‘g‘ri.');if(!r.slots||!r.slots.length)throw new Error('Vaqtni tanlang.');
    if(r.kind==='note'){if(!String(r.note||'').trim())throw new Error('Izohni kiriting.')}else if(!r.name||!r.group||!r.module)throw new Error('Ism familiya, guruh va modul majburiy.');
    r.slots.forEach(function(t){if((day.slots[r.sup]||[]).indexOf(t)<0)throw new Error('Tanlangan vaqt ish vaqtiga to‘g‘ri kelmaydi ('+t+').');if(r.date+'T'+t<=now)throw new Error('O‘tib ketgan vaqtni band qilib bo‘lmaydi ('+t+').');
     if(cur.items.some(function(x){return x.sup===r.sup&&x.date===r.date&&x.time===t}))throw new Error('Bu vaqt band ('+t+'). Sahifani yangilang.');
     add.push({id:rid(),sup:r.sup,date:r.date,time:t,kind:r.kind==='note'?'note':'student',name:r.name||'',group:r.group||'',module:r.module||'',note:r.note||'',by:'supporter',byName:o.me.name,at:now+':00'})});
    cur.items=cur.items.concat(add);localStorage.setItem(KEY,JSON.stringify(cur));try{window.dispatchEvent(new Event('newaction:supbook-updated'))}catch(e){}return board()},
   cancel:async function(it){var cur=rd(),n=cur.items.length;cur.items=cur.items.filter(function(x){return x.id!==it.id});if(cur.items.length===n)throw new Error('Band topilmadi (yangilangan bo‘lishi mumkin).');localStorage.setItem(KEY,JSON.stringify(cur));try{window.dispatchEvent(new Event('newaction:supbook-updated'))}catch(e){}return board()},
   subscribe:function(fn){var h=function(e){if(!e.key||e.key===KEY)fn()};window.addEventListener('storage',h);window.addEventListener('newaction:supbook-updated',fn);return function(){window.removeEventListener('storage',h);window.removeEventListener('newaction:supbook-updated',fn)}},
   count:function(date){var n=o.now();return rd().items.filter(function(x){return x.sup===o.me.id&&x.date===(date||n.date)}).length},
   upcoming:function(limit){var n=o.now();return rd().items.filter(function(x){return x.sup===o.me.id&&(x.date+'T'+x.time)>n.iso}).sort(function(a,b){return(a.date+a.time).localeCompare(b.date+b.time)}).slice(0,limit||3)}
  };
 }

 /* ------------------------------------------------------------------ o'quvchi oynasi (server funksiyalari) */
 function openStudent(o){
  css();var sb=o.sb;
  if(!sb){(o.toast||function(){})('Internetga ulanib bo‘lmadi. Qayta kirib ko‘ring.');return}
  var call=async function(fn,args){var r;try{r=await sb.rpc(fn,args||{})}catch(e){throw new Error('Internetga ulanib bo‘lmadi.')}if(r.error)throw new Error(r.error.message||'Xatolik');return r.data};
  var dlg=mkDialog('sbk-modal','<div><div class="sbk-mh"><h3>🎧 Supporterga yozilish</h3><button type="button" data-x aria-label="Yopish">×</button></div><div class="sbk-mb"><div id="sbk-host"></div></div></div>');
  var inst=mount(dlg.querySelector('#sbk-host'),{mode:'student',accent:o.accent||'#751d35',toast:o.toast,poll:15000,defaults:o.defaults||{},
   load:function(){return call('student_sup_board')},
   book:function(r){return call('student_sup_book',{p_sup:r.sup,p_date:r.date,p_slots:r.slots,p_name:r.name,p_group:r.group,p_module:r.module,p_note:r.note||''})},
   cancel:function(it){return call('student_sup_cancel',{p_id:it.id})}});
  dlg.addEventListener('close',function(){inst.destroy()});
  return inst;
 }

 window.SupBook={mount:mount,localProvider:localProvider,openStudent:openStudent,slotsFromSched:slotsFromSched,KEY:KEY};
})();
