/* NAAdjLate — tasdiqlangan oylikka keyin yozilgan mukofot/jarimalar (Dilmurod, 2026-12-27).
   Oddiy tasdiqda (approvals[]) o'sha paytgacha yozilgan mukofot/jarima qatorning reward/penalty siga kirgan bo'ladi,
   shuning uchun faqat tasdiqdan KEYIN (a.at) yozilganlari qo'shiladi. Qo'lda kiritilgan oylikda (manual) ular qatorda yo'q — hammasi qo'shiladi.
   row(a, r) — qatorning yangi nusxasi (asl obyekt o'zgarmaydi): reward/penalty + adjR/adjP/adjList. Faqat haqiqiy rejimda. */
window.NAAdjLate=(function(){
 var KEY='newActionPayAdjustV1';
 function all(){try{var v=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(v)?v:[]}catch(e){return []}}
 function T(x){var t=Date.parse(x||'');return isNaN(t)?0:t}
 function list(a,r){
  if(!a||!r||!(window.NA_DEMO_OFF&&window.NA_DEMO_OFF()))return [];
  return all().filter(function(x){return x&&x.branch===a.branch&&x.month===a.month&&(x.worker===r.name||(x.worker==='Filial menejeri'&&r.role==='Filial menejeri'))&&(a.manual||T(x.at)>T(a.at))})}
 function row(a,r){var l=list(a,r);if(!l.length)return r;var b=0,f=0;
  l.forEach(function(x){var n=Number(x.amount)||0;if(x.kind==='bonus')b+=n;else f+=n});
  return Object.assign({},r,{reward:Number(r.reward||0)+b,penalty:Number(r.penalty||0)+f,adjR:b,adjP:f,adjList:l})}
 return {list:list,row:row}
})();

/* NAMyPay — xodimning O'Z panelidagi oyligi (Dilmurod, 2026-12-29).
   1) «Joriy oylik» 2027-yil yanvardan haqiqiy ishlaydi: undan oldingi oylarda (sinov edi) o'z panelida 0 — off(oy).
   2) «Tasdiqlangan oylik» — menejer/direktordagi «Oylik moliya» bilan bir xil hisob: rows({id,name,role,branch}) faqat shu xodimning qatorlari.
      Formula salarySummary bilan bir xil: qoldi = tasdiqlangan + bonus − jarima − avans − berilgan (keyin yozilgan bonus/jarima NAAdjLate orqali).
   Hech narsa yozmaydi, faqat o'qiydi. Direktor/menejer/admin filial hisoblari bundan foydalanmaydi. */
window.NAMyPay=(function(){
 var FROM='2027-01',FM='Filial menejeri',MON=['Yanvar','Fevral','Mart','Aprel','May','Iyun','Iyul','Avgust','Sentabr','Oktabr','Noyabr','Dekabr'];
 var NOTE='Joriy oylik 2027-yil yanvardan hisoblanadi.',NOTE2='Oldingi oylar hisobi sinov uchun edi. Tasdiqlangan oyligingiz alohida ko‘rsatiladi.';
 function J(k){try{return JSON.parse(localStorage.getItem(k)||'null')||{}}catch(e){return {}}}
 function A(x){return Array.isArray(x)?x:[]}
 function N(x){return Number(x)||0}
 function real(){return !!(window.NA_DEMO_OFF&&window.NA_DEMO_OFF())}
 function off(m){return real()&&String(m||'')<FROM}
 function esc(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
 function fmt(n){return String(Math.round(N(n))).replace(/\B(?=(\d{3})+(?!\d))/g,' ')}
 function so(n){return fmt(n)+' so‘m'}
 function label(m){var p=String(m).split('-');return (MON[Number(p[1])-1]||'')+' '+p[0]}
 function rows(o){
  if(!o||!o.name)return [];
  var ex=A(J('newActionFinanceMockV1').expenses),adj=A(J('newActionPayAdjustV1')),out=[];
  /* bir xil ismli boshqa faol xodim bo'lsa — faqat o'z filialidagi qatorlar */
  var twin=A(J('newActionStaffRegistryV1').list).some(function(x){return x&&x.name===o.name&&x.status==='Faol'&&o.id&&x.id!==o.id});
  A(J('newActionPayrollDemoV1').approvals).forEach(function(a){
   if(!a||!Array.isArray(a.rows)||(a.sample&&real())||(twin&&a.branch!==o.branch))return;
   a.rows.forEach(function(r0){
    if(!r0||!(r0.name===o.name||(o.role===FM&&r0.name===FM&&a.branch===o.branch)||(o.alias&&r0.name===o.alias)))return;
    var r=window.NAAdjLate.row(a,r0),al=r.name===o.alias;
    var mine=ex.filter(function(x){return x&&x.branch===a.branch&&String(x.payrollMonth||x.date||'').slice(0,7)===a.month&&(x.payrollWorker===r.name||(al&&(x.payrollKey===r.name||x.payrollWorker===o.name)))});
    var S=function(k){return mine.filter(function(x){return (x.payrollKind==='salary')===k}).reduce(function(n,x){return n+N(x.amount)},0)};
    var net=N(r.accrued!=null?r.accrued:r.approved)+N(r.reward)-N(r.penalty),adv=N(r.advance)+S(false),paid=S(true),left=a.settled?0:Math.max(0,net-adv-paid);
    out.push({month:a.month,branch:a.branch,accrued:N(r.accrued!=null?r.accrued:r.approved),reward:N(r.reward),penalty:N(r.penalty),advance:adv,paid:a.settled?Math.max(paid,net-adv):paid,left:left,groups:A(r.groups),
     adj:adj.filter(function(x){return x&&x.branch===a.branch&&x.month===a.month&&(x.worker===r.name||(x.worker===FM&&r.role===FM))})})})});
  return out.sort(function(x,y){return y.month.localeCompare(x.month)||(y.branch===o.branch)-(x.branch===o.branch)})}
 function why(x,k){var t=x.adj.filter(function(a){return (a.kind==='bonus')===(k==='bonus')}).map(function(a){return a.reason}).filter(Boolean).join(' · ');return t?'<small>'+esc(t)+'</small>':''}
 function sg(c,n){return n?c+so(n):so(0)}
 /* telefon panellari (o'qituvchi, supporter) */
 function card(x,badge){return '<section class="mm-hero sp-sal" style="margin-top:14px"><span>'+esc(label(x.month))+' · tasdiqlangan</span><strong>'+fmt(x.accrued+x.reward)+' <i>so‘m</i></strong><div class="mm-hero-in"><div><small>Qolgan summa</small><b>'+fmt(x.left)+'</b></div><div><small>Oylik sifatida berilgan</small><b>'+fmt(x.paid)+'</b></div></div><div class="sp-st">'+(badge||'')+'</div></section>'+
  '<section class="panel" data-my-pay="'+esc(x.month+'|'+x.branch)+'"><p class="eyebrow">HISOB-KITOB · '+esc(x.branch)+'</p><div class="sp-rows">'+
  [['accrued','Tasdiqlangan oylik',so(x.accrued),''],['reward','Bonus',sg('+',x.reward),why(x,'bonus')],['penalty','Jarima',sg('−',x.penalty),why(x,'fine')],['advance','Avans (oldindan berilgan)',sg('−',x.advance),''],['paid','Oylik sifatida berilgan',sg('−',x.paid),''],['left','Qolgan summa',so(x.left),'']]
   .map(function(z){return '<div'+(z[0]==='left'?' class="tot"':'')+'><span>'+z[1]+z[3]+'</span><b data-mp="'+z[0]+'">'+z[2]+'</b></div>'}).join('')+'</div></section>'+
  (x.groups.length?'<section class="panel"><p class="eyebrow">GURUHLAR BO‘YICHA</p>'+x.groups.map(function(g){return '<div class="sp-rows-i"><span><b>'+esc(g.name)+'</b><small>'+esc(g.students||'—')+' o‘quvchi · '+esc(g.lessons||'—')+' dars</small></span><b>'+so(g.accrued||g.amount)+'</b></div>'}).join('')+'</section>':'')}
 function zero(m,inner){return '<section class="mm-hero sp-sal"><span>Joriy oylik · '+esc(label(m))+'</span><strong data-pay-cur>0 <i>so‘m</i></strong>'+(inner?'<div class="mm-hero-in">'+inner+'</div>':'')+'</section><section class="panel" data-pay-note><h3>'+NOTE+'</h3><p class="muted">'+NOTE2+'</p></section>'}
 /* kompyuter panellari (menejer, admin) */
 function table(list){return '<div class="table-scroll"><table class="data-table"><thead><tr><th>Oy</th><th>Tasdiqlangan oylik</th><th>Bonus</th><th>Jarima</th><th>Avans</th><th>Oylik sifatida berilgan</th><th>Qolgan summa</th></tr></thead><tbody>'+
  (list.map(function(x){var c=function(k,t,s){return '<td><span data-mp="'+k+'">'+t+'</span>'+(s?'<br>'+s:'')+'</td>'};return '<tr data-my-pay="'+esc(x.month+'|'+x.branch)+'"><td><b>'+esc(label(x.month))+'</b><br><small>'+esc(x.branch)+'</small></td>'+c('accrued',so(x.accrued))+c('reward',sg('+',x.reward),why(x,'bonus'))+c('penalty',sg('−',x.penalty),why(x,'fine'))+c('advance',sg('−',x.advance))+c('paid',sg('−',x.paid))+'<td><b data-mp="left">'+so(x.left)+'</b></td></tr>'}).join('')||'<tr><td colspan="7">Hali tasdiqlangan oylik yo‘q.</td></tr>')+'</tbody></table></div>'}
 return {FROM:FROM,NOTE:NOTE,NOTE2:NOTE2,off:off,rows:rows,card:card,zero:zero,table:table}
})();
