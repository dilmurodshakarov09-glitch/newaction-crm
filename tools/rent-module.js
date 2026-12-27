/* NA-RENT: filial ijarasi (Moliya → Oylik moliya). Direktor oyiga summani belgilaydi, to‘lovni direktor/menejer/admin kiritadi,
   tahrirlaydi va o‘chiradi. Ko‘rsatiladi: berilishi kerak / berildi / qoldi.
   MANBA FAYL: tools/rent-module.js. director.html, manager.html, admin.html ichiga `python3 tools/gen_rent_module.py` bilan ko‘chiriladi —
   HTMLdagi nusxani qo‘lda o‘zgartirmang.
   Ma’lumot:
   - newActionRentPlanV1 = [{id,branch,from:'YYYY-MM',amount,only?,by,byName,at,edits?:[…]}]  (kerak bo‘lgan oylik ijara summasi; faqat direktor yozadi)
   - To‘lovlar newActionFinanceMockV1.expenses ichida, category:'Ijara' (Xarajatlar bo‘limi bilan bir xil yozuv):
     {id:'rent-…',rentId,rentMonth:'YYYY-MM',date,branch,amount,method,reason,staff,staffName,edits?:[…]}
     Qo‘lda Xarajatlarga kiritilgan “Ijara” yozuvlari ham (oyi sanasidan olinadi) “berildi”ga kiradi.
   - newActionRentV1 — eski “ijarani tasdiqlash” yozuvlari: faqat o‘qiladi (oyini aniqlash uchun), yangi kodda yozilmaydi. */
(()=>{
 const view=document.querySelector('#view-finance');if(!view)return;
 const body=view.querySelector('#fin-body');if(!body)return;
 const PK='newActionRentPlanV1',RK='newActionRentV1',FK='newActionFinanceMockV1';
 const rd=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(k)||'null');return v==null?d:v}catch(e){return d}};
 const wr=(k,v)=>localStorage.setItem(k,JSON.stringify(v));
 const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const money=n=>Number(n||0).toLocaleString('uz-UZ')+' so‘m';
 const fmtN=n=>Number(n||0).toLocaleString('en-US').replace(/,/g,' ');
 const digits=s=>Number(String(s||'').replace(/\D/g,''))||0;
 const today=()=>window.DirectorStore&&DirectorStore.today?DirectorStore.today():new Date().toISOString().slice(0,10);
 const curM=()=>today().slice(0,7);
 const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,7);
 const toast=m=>{if(typeof directorToast==='function')directorToast(m)};
 const changed=()=>document.dispatchEvent(new CustomEvent('director:finance-changed'));
 const mName=m=>new Date(Number(m.slice(0,4)),Number(m.slice(5))-1,1).toLocaleDateString('uz-UZ',{month:'long',year:'numeric'});
 const shiftM=(m,n)=>{const d=new Date(Number(m.slice(0,4)),Number(m.slice(5))-1+n,1);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')};
 const monthsBetween=(a,b)=>{const out=[];let m=a;while(m<=b&&out.length<60){out.push(m);m=shiftM(m,1)}return out};
 const WHO={director:'Direktor',manager:'Filial menejeri',admin:'Administrator'};
 const role=()=>{try{return (window.NewActionStaff&&NewActionStaff.panel&&NewActionStaff.panel())||'director'}catch(e){return 'director'}};
 const who=()=>WHO[role()]||'Direktor';
 const isDir=()=>role()==='director';
 const meName=()=>{try{const m=window.NewActionStaff&&NewActionStaff.me&&NewActionStaff.me();return (m&&m.name)||''}catch(e){return ''}};
 const thousands=f=>{const p=f.selectionStart||0,d=f.value.slice(0,p).replace(/\D/g,'').length;f.value=f.value.replace(/\D/g,'').replace(/\B(?=(\d{3})+(?!\d))/g,' ');let c=0,n=0;while(c<f.value.length&&n<d){if(/\d/.test(f.value[c]))n++;c++}try{f.setSelectionRange(c,c)}catch(e){}};
 const css=document.createElement('style');css.textContent='.rent-plan{align-items:flex-end}#view-finance .fin-filters label.rent-only{display:flex!important;flex-direction:row!important;align-items:center;gap:8px;min-height:40px;color:#52647a;font-size:13px;font-weight:600;cursor:pointer}#view-finance .fin-filters label.rent-only input[type=checkbox]{width:18px!important;height:18px!important;min-width:18px;min-height:0!important;padding:0!important;margin:0;accent-color:#123ea5;flex:none}.rent-h{margin:20px 0 8px;color:#17365d}.rent-act{white-space:nowrap}.rent-act button{margin-left:4px}.rent-edited{color:#8a6d1d;cursor:help}.rent-src{color:#7a889c}.rent-over{color:#a15c00}';document.head.append(css);

 /* ---- ma’lumot ---- */
 function snap(){
  const lm={};rd(RK,[]).forEach(r=>{if(r&&r.id)lm[r.id]=r.month});
  return{lm,
   exp:(rd(FK,{}).expenses||[]).filter(x=>x&&x.category==='Ijara'),
   plans:rd(PK,[]).filter(p=>p&&p.branch&&/^\d{4}-\d{2}$/.test(String(p.from))&&Number(p.amount)>=1000)};
 }
 const monthOf=(x,S)=>x.rentMonth||(x.rentId&&S.lm[x.rentId])||String(x.date||'').slice(0,7);
 function dueOf(S,b,m){
  const l=S.plans.filter(p=>p.branch===b),exact=l.find(p=>p.from===m);if(exact)return exact;
  return l.filter(p=>!p.only&&p.from<m).sort((a,c)=>c.from.localeCompare(a.from))[0]||null;
 }
 function sumry(S,b,m){
  const plan=dueOf(S,b,m),pay=S.exp.filter(x=>x.branch===b&&monthOf(x,S)===m),paid=pay.reduce((n,x)=>n+Number(x.amount||0),0),due=plan?Number(plan.amount):null;
  return{plan,pay,paid,due,remaining:due==null?null:Math.max(0,due-paid),over:due==null?0:Math.max(0,paid-due)};
 }
 const badge=s=>s.due==null?'<span class="fin-kind-badge" style="background:#eef1f6;color:#5a6b85">Summa belgilanmagan</span>':s.remaining===0?'<span class="fin-kind-badge payment">To‘liq yopildi</span>':'<span class="fin-kind-badge" style="background:#fff4e5;color:#a15c00">Yopilmagan · qoldiq '+money(s.remaining)+'</span>';

 /* ---- ko‘rinish ---- */
 function payRow(x){
  const ed=Array.isArray(x.edits)?x.edits:[],last=ed[ed.length-1],tip=ed.map(e=>String(e.at||'').slice(0,10)+' · '+(e.by||'')+(e.byName?' '+e.byName:'')+': '+money(e.before&&e.before.amount)+' → '+money(e.after&&e.after.amount)).join(' | ');
  return `<tr><td>${esc(x.date)}</td><td><b>${money(x.amount)}</b>${last?`<br><small class="rent-edited" title="${esc(tip)}">✎ tahrirlangan · ${esc(last.by||'')}${last.byName?' '+esc(last.byName):''} · ${esc(String(last.at||'').slice(0,10))}</small>`:''}</td><td>${esc(x.method||'')}</td><td>${esc(x.staff||'')}${x.staffName?' · '+esc(x.staffName):''}${x.rentId?'':'<br><small class="rent-src">Xarajatlar bo‘limidan</small>'}</td><td>${esc(x.reason||'')}</td><td class="rent-act"><button type="button" data-rentpay-edit="${esc(x.id)}">Tahrirlash</button><button type="button" class="danger" data-rentpay-del="${esc(x.id)}">O‘chirish</button></td></tr>`;
 }
 /* Ijara blokining o‘z oyi: standart — ochilgan oy, lekin kelajak oy oynasida (oylik keyingi oyda beriladi) joriy oy;
    «Qaysi oy ijarasi» tanlovi faqat shu blokni almashtiradi. sel = {k:'filial|oy',m} */
 let last=null,sel=null;
 const rentM=o=>sel&&sel.k===o.branch+'|'+o.m?sel.m:(o.m>curM()?curM():o.m);
 function redraw(m){const el=body.querySelector('[data-rent-block]');if(!last||!el)return;sel={k:last.branch+'|'+last.m,m};el.innerHTML=monthHTML(last,snap())}
 const openMonths=(S,b,m)=>{const f=S.plans.filter(p=>p.branch===b).map(p=>p.from).sort()[0];return f?monthsBetween(f,curM()).filter(x=>x!==m&&(sumry(S,b,x).remaining||0)>0):[]};
 function monthHTML(o,S){
  const b=o.branch,m=rentM(o),s=sumry(S,b,m),dir=isDir(),money=o.money,cur=curM();
  const opts=[...new Set([...(o.m>cur?[o.m]:[]),m,...monthsBetween(shiftM(cur,-23),cur)])].sort().reverse();
  const pick=`<div class="fin-filters"><label>Qaysi oy ijarasi<select data-rent-month>${opts.map(v=>`<option value="${esc(v)}" ${v===m?'selected':''}>${esc(mName(v))}</option>`).join('')}</select></label></div>`;
  const debt=openMonths(S,b,m).map(x=>`<p class="fin-note rent-over" data-rent-debt>⚠ ${esc(mName(x))} ijarasidan ${money(sumry(S,b,x).remaining)} qolgan. <button type="button" data-rent-pick="${esc(x)}">Ochish</button></p>`).join('');
  const strip=`<div class="fin-metrics"><article><small>Boshqa xodimlar jami</small><strong>${money(o.others)}</strong></article><article><small>Ijara · berilishi kerak</small><strong>${s.due==null?'Belgilanmagan':money(s.due)}</strong></article><article><small>Ijara · berildi</small><strong>${money(s.paid)}</strong></article><article><small>Ijara · qoldi</small><strong>${s.due==null?'—':money(s.remaining)}</strong></article><article><small>Boshqa xodimlar + ijara (kerak)</small><strong>${money(o.others+(s.due||0))}</strong></article></div>`;
  const status=`<p>${badge(s)}${s.over?` <span class="rent-over">Ortiqcha berilgan: ${money(s.over)}</span>`:''}</p>`;
  const own=s.plan?`Amaldagi summa: <b>${money(s.plan.amount)}</b> · ${esc(mName(s.plan.from))} dan${s.plan.only?' (faqat shu oy uchun)':''}.`:'Ijara summasi hali belgilanmagan.';
  const planArea=dir
   ?`<form id="rent-plan-form" class="fin-filters rent-plan" data-branch="${esc(b)}" data-month="${esc(m)}"><label>Filial ijarasi · oyiga<input name="amount" type="text" inputmode="numeric" data-rent-money required placeholder="1 800 000" value="${s.plan?fmtN(s.plan.amount):''}"></label><label class="rent-only"><input type="checkbox" name="only" ${s.plan&&s.plan.from===m&&s.plan.only?'checked':''}><span>Faqat shu oy uchun</span></label><button class="primary" type="submit">${s.plan&&s.plan.from===m?'Summani yangilash':'Summani belgilash'}</button><p role="alert"></p></form><p class="fin-note">${own} Siz kiritgan summa <b>${esc(mName(m))}</b> oyidan boshlab keyingi oylarga ham qo‘llanadi, oldingi oylar o‘zgarmaydi. Faqat bitta oy boshqacha bo‘lsa, “Faqat shu oy uchun”ni belgilang.</p>`
   :`<p class="fin-note">${own} Filial ijarasi summasini direktor belgilaydi va o‘zgartiradi; to‘lovni esa siz kiritishingiz mumkin.</p>`;
  const plist=S.plans.filter(p=>p.branch===b).sort((x,y)=>y.from.localeCompare(x.from));
  const hist=dir&&plist.length?`<details class="fp-breakdown"><summary>Ijara summasi tarixi · ${plist.length}</summary><div class="table-scroll"><table class="data-table"><thead><tr><th>Boshlanish oyi</th><th>Summa</th><th>Amal qilishi</th><th>Kim kiritdi</th><th></th></tr></thead><tbody>${plist.map(p=>`<tr><td>${esc(mName(p.from))}</td><td>${money(p.amount)}</td><td>${p.only?'Faqat shu oy':'Keyingi oylarga ham'}</td><td>${esc(p.by||'')}${p.byName?' · '+esc(p.byName):''}${(p.edits||[]).length?`<br><small class="rent-edited">tahrirlangan · ${p.edits.length} marta</small>`:''}</td><td class="rent-act"><button type="button" data-rentplan-go="${esc(p.from)}">Tahrirlash</button><button type="button" class="danger" data-rentplan-del="${esc(p.id)}">Olib tashlash</button></td></tr>`).join('')}</tbody></table></div></details>`:'';
  const rows=window.NA_NEWEST?window.NA_NEWEST(s.pay):s.pay.slice().reverse();
  const table=`<h4 class="rent-h">To‘lovlar · ${esc(mName(m))}</h4><div class="table-scroll"><table class="data-table"><thead><tr><th>Sana</th><th>Summa</th><th>To‘lov usuli</th><th>Kim kiritdi</th><th>Izoh</th><th></th></tr></thead><tbody>${rows.map(payRow).join('')||'<tr><td colspan="6">Bu oyda ijara to‘lovi kiritilmagan.</td></tr>'}</tbody><tfoot><tr><th>Jami berildi</th><th>${money(s.paid)}</th><th colspan="4"></th></tr></tfoot></table></div>`;
  let form;
  if(s.due==null)form=`<p class="fin-note">To‘lov kiritish uchun avval ${dir?'yuqorida ijara summasini belgilang':'direktor shu filial ijara summasini belgilashi kerak'}.</p>`;
  else if(m>cur)form='<p class="fin-note">Kelajak oyi ijarasi uchun to‘lov kiritib bo‘lmaydi. To‘lov kiritish uchun yuqorida «Qaysi oy ijarasi»ni tanlang.</p>';
  else if(s.remaining===0)form=`<p class="fin-note">Bu oy ijarasi to‘liq yopilgan${s.over?`, ${money(s.over)} ortiqcha berilgan`:''}.</p>`;
  else form=`<h4 class="rent-h">Ijara to‘lovini kiritish</h4><form id="rent-pay-form" class="fin-filters rent-plan" data-branch="${esc(b)}" data-month="${esc(m)}"><label>Beriladigan summa<input name="amount" type="text" inputmode="numeric" data-rent-money required value="${fmtN(s.remaining)}"></label><label>To‘lov usuli<select name="method"><option>Naqd</option><option>Click</option><option>Terminal</option></select></label><label>Sana<input name="date" type="date" value="${esc(today())}" max="${esc(today())}" required></label><label style="flex:1 1 220px">Izoh (ixtiyoriy)<input name="note" type="text" maxlength="200" placeholder="Masalan: 1-qism"></label><button class="primary" type="submit">To‘lovni kiritish</button><p role="alert"></p></form>`;
  return `<h3>Ijara · ${esc(mName(m))}</h3><p class="fin-note">Filial ijarasi oyiga belgilangan summa bo‘yicha hisoblanadi. To‘lov bir necha qismda berilishi mumkin: har biri shu yerda va Xarajatlar bo‘limida “Ijara” sifatida ko‘rinadi. To‘lovni direktor, menejer va administrator kiritadi, tahrirlaydi va o‘chiradi.</p>${pick}${debt}${strip}${status}${s.due==null?planArea+hist+form+table:form+table+planArea+hist}`;
 }
 function yearHTML(o,S){
  const b=o.branch,money=o.money,months=monthsBetween(o.start,o.m);let td=0,tp=0,tr=0;
  const rows=months.map(mm=>{const s=sumry(S,b,mm);if(s.due!=null){td+=s.due;tr+=s.remaining}tp+=s.paid;return `<tr><td>${esc(mName(mm))}</td><td>${s.due==null?'—':money(s.due)}</td><td>${money(s.paid)}</td><td>${s.due==null?'—':money(s.remaining)}</td><td>${badge(s)}</td><td><button type="button" data-rent-go="${esc(mm)}">Batafsil</button></td></tr>`}).join('');
  const strip=`<div class="fin-metrics"><article><small>Boshqa xodimlar jami</small><strong>${money(o.others)}</strong></article><article><small>Ijara · berilishi kerak</small><strong>${money(td)}</strong></article><article><small>Ijara · berildi</small><strong>${money(tp)}</strong></article><article><small>Ijara · qoldi</small><strong>${money(tr)}</strong></article><article><small>Boshqa xodimlar + ijara (kerak)</small><strong>${money(o.others+td)}</strong></article></div>`;
  return `<h3>Ijara · o‘quv yili</h3>${strip}<div class="table-scroll"><table class="data-table"><thead><tr><th>Oy</th><th>Berilishi kerak</th><th>Berildi</th><th>Qoldi</th><th>Holat</th><th></th></tr></thead><tbody>${rows||'<tr><td colspan="6">Oy yo‘q.</td></tr>'}</tbody><tfoot><tr><th>Jami</th><th>${money(td)}</th><th>${money(tp)}</th><th>${money(tr)}</th><th></th><th></th></tr></tfoot></table></div>`;
 }
 window.NewActionRent={html(o){const S=snap();if(o.year)return yearHTML(o,S);last=o;return `<div data-rent-block>${monthHTML(o,S)}</div>`}};

 /* ---- amallar ---- */
 const err=(form,t)=>{const p=form.querySelector('[role=alert]');if(p)p.textContent=t};
 function savePlan(form){
  if(!isDir()){err(form,'Ijara summasini faqat direktor belgilaydi.');return}
  const f=new FormData(form),b=form.dataset.branch,m=form.dataset.month,amount=digits(f.get('amount')),only=f.get('only')==='on';
  if(!amount||amount<1000||amount%1000){err(form,'Ijara summasini 1 000 so‘m birliklarida kiriting.');return}
  const l=rd(PK,[]),i=l.findIndex(p=>p.branch===b&&p.from===m),now=new Date().toISOString();
  if(i>=0){const p=l[i];if(Number(p.amount)!==amount||!!p.only!==only){(p.edits=Array.isArray(p.edits)?p.edits:[]).push({at:now,by:who(),byName:meName(),before:{amount:Number(p.amount),only:!!p.only},after:{amount,only}});p.amount=amount;p.only=only}}
  else l.push({id:uid(),branch:b,from:m,amount,only,by:who(),byName:meName(),at:now});
  wr(PK,l);changed();toast('Ijara summasi saqlandi: '+money(amount));
 }
 function addPayment(form){
  const f=new FormData(form),b=form.dataset.branch,m=form.dataset.month,amount=digits(f.get('amount')),date=String(f.get('date')||''),method=String(f.get('method')||'Naqd'),note=String(f.get('note')||'').trim();
  const S=snap(),s=sumry(S,b,m);
  if(s.due==null){err(form,'Avval direktor ijara summasini belgilashi kerak.');return}
  if(m>curM()){err(form,'Kelajak oyi ijarasi uchun to‘lov kiritib bo‘lmaydi.');return}
  if(!amount||amount<1000||amount%1000){err(form,'Summani 1 000 so‘m birliklarida kiriting.');return}
  if(amount>s.remaining){err(form,'Summa qolgan ijaradan oshmasin (qoldi: '+money(s.remaining)+').');return}
  if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||date>today()){err(form,'Sanani to‘g‘ri kiriting (kelajak sanasi bo‘lmaydi).');return}
  const id=uid(),fin=rd(FK,{});fin.expenses=Array.isArray(fin.expenses)?fin.expenses:[];
  fin.expenses.push({id:'rent-'+id,rentId:id,rentMonth:m,createdAt:new Date().toISOString(),date,branch:b,name:'Ijara · '+mName(m),category:'Ijara',recipient:'Bino egasi',amount,method,reason:note||(m+' oyi ijarasi'),staff:who(),staffName:meName()});
  wr(FK,fin);changed();toast('Ijara to‘lovi kiritildi: '+money(amount));
 }
 function delPayment(id){
  const fin=rd(FK,{}),x=(fin.expenses||[]).find(e=>e&&e.id===id&&e.category==='Ijara');if(!x){toast('Yozuv topilmadi.');return}
  fin.expenses=fin.expenses.filter(e=>e!==x&&e.id!==id);wr(FK,fin);changed();toast('Ijara to‘lovi o‘chirildi.');
 }
 function editDialog(id){
  const x=(rd(FK,{}).expenses||[]).find(e=>e&&e.id===id&&e.category==='Ijara');if(!x){toast('Yozuv topilmadi.');return}
  const S=snap(),oldM=monthOf(x,S),cur=curM(),ms=[...new Set([...monthsBetween(shiftM(cur,-23),cur),oldM])].sort().reverse();
  const d=document.createElement('dialog');d.className='fin-record-dialog';
  d.innerHTML=`<form><header><h3>Ijara to‘lovi · tahrirlash</h3><button type="button" data-close aria-label="Yopish">×</button></header><div class="fin-record-fields"><label>Sana<input type="date" name="date" value="${esc(x.date)}" max="${esc(today())}" required></label><label>Summa<input type="text" name="amount" inputmode="numeric" data-rent-money value="${fmtN(x.amount)}" required></label><label>To‘lov usuli<select name="method">${[...new Set([x.method,'Naqd','Click','Terminal'].filter(Boolean))].map(v=>`<option ${v===x.method?'selected':''}>${esc(v)}</option>`).join('')}</select></label><label>Qaysi oy ijarasi<select name="month">${ms.map(v=>`<option value="${esc(v)}" ${v===oldM?'selected':''}>${esc(mName(v))}</option>`).join('')}</select></label><label>Izoh <small>(ixtiyoriy)</small><textarea name="reason">${esc(x.reason||'')}</textarea></label><p class="fin-record-hint">Summani 1 000 so‘m birliklarida kiriting. O‘zgarish Xarajatlar bo‘limida ham yangilanadi, tahrir tarixi saqlanadi.</p><p role="alert"></p><div class="fin-record-footer"><button type="button" data-close>Bekor qilish</button><button class="primary" type="submit">Saqlash</button></div></div></form>`;
  document.body.append(d);d.showModal();
  d.addEventListener('close',()=>d.remove());
  d.addEventListener('click',e=>{if(e.target.closest('[data-close]'))d.close()});
  d.addEventListener('input',e=>{if(e.target.matches&&e.target.matches('[data-rent-money]'))thousands(e.target)});
  d.querySelector('form').addEventListener('submit',e=>{
   e.preventDefault();const form=e.target,f=new FormData(form),amount=digits(f.get('amount')),date=String(f.get('date')||''),method=String(f.get('method')||x.method||'Naqd'),newM=String(f.get('month')||oldM),reason=String(f.get('reason')||'').trim();
   if(!amount||amount<1000||amount%1000){err(form,'Summani 1 000 so‘m birliklarida kiriting.');return}
   if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||date>today()){err(form,'Sanani to‘g‘ri kiriting (kelajak sanasi bo‘lmaydi).');return}
   if(newM>cur){err(form,'Kelajak oyi ijarasi uchun to‘lov bo‘lmaydi.');return}
   const fin=rd(FK,{}),row=(fin.expenses||[]).find(r=>r&&r.id===id);if(!row){err(form,'Yozuv o‘zgargan yoki topilmadi.');return}
   const S2=snap(),sm=sumry(S2,row.branch,newM),others=sm.pay.filter(p=>p.id!==id).reduce((n,p)=>n+Number(p.amount||0),0);
   if(sm.due!=null&&others+amount>sm.due&&!(newM===oldM&&amount<=Number(row.amount))){err(form,'Summa qolgan ijaradan oshmasin (eng ko‘pi: '+money(Math.max(0,sm.due-others))+').');return}
   const before={amount:Number(row.amount),date:row.date,method:row.method,month:oldM,reason:row.reason||''},after={amount,date,method,month:newM,reason};
   if(JSON.stringify(before)===JSON.stringify(after)){d.close();return}
   (row.edits=Array.isArray(row.edits)?row.edits:[]).push({at:new Date().toISOString(),by:who(),byName:meName(),before,after});
   Object.assign(row,{amount,date,method,reason,rentMonth:newM});if(row.rentId)row.name='Ijara · '+mName(newM);
   wr(FK,fin);d.close();changed();toast('Ijara to‘lovi yangilandi.');
  });
 }
 const arm=(btn,txt)=>{if(!btn.dataset.sure){btn.dataset.sure='1';btn.dataset.txt=btn.textContent;btn.textContent=txt;setTimeout(()=>{if(btn.isConnected){delete btn.dataset.sure;btn.textContent=btn.dataset.txt}},4000);return false}return true};
 view.addEventListener('input',e=>{if(e.target.matches&&e.target.matches('[data-rent-money]'))thousands(e.target)});
 view.addEventListener('change',e=>{if(e.target.matches&&e.target.matches('[data-rent-month]'))redraw(e.target.value)});
 view.addEventListener('submit',e=>{
  if(e.target.id==='rent-plan-form'){e.preventDefault();savePlan(e.target)}
  else if(e.target.id==='rent-pay-form'){e.preventDefault();addPayment(e.target)}
 });
 view.addEventListener('click',e=>{
  const t=e.target.closest&&e.target.closest('[data-rentpay-edit],[data-rentpay-del],[data-rentplan-del],[data-rentplan-go],[data-rent-go],[data-rent-pick]');if(!t)return;
  if(t.dataset.rentPick||t.dataset.rentplanGo){redraw(t.dataset.rentPick||t.dataset.rentplanGo);return}
  if(t.dataset.rentpayEdit){editDialog(t.dataset.rentpayEdit);return}
  if(t.dataset.rentpayDel){if(arm(t,'Ha, o‘chirish'))delPayment(t.dataset.rentpayDel);return}
  if(t.dataset.rentplanDel){
   if(!isDir()){toast('Ijara summasini faqat direktor o‘zgartiradi.');return}
   if(arm(t,'Ha, olib tashlash')){wr(PK,rd(PK,[]).filter(p=>p.id!==t.dataset.rentplanDel));changed();toast('Ijara summasi olib tashlandi.')}
   return}
  const go=t.dataset.rentGo;
  if(go){const ms=view.querySelector('[data-approved-month]'),bs=view.querySelector('#fin-branch');if(ms&&[...ms.options].some(o=>o.value===go)){sel={k:(bs?bs.value:'')+'|'+go,m:go};ms.value=go;ms.dispatchEvent(new Event('change',{bubbles:true}))}else toast('Bu oy ro‘yxatda yo‘q.')}
 });
})();
