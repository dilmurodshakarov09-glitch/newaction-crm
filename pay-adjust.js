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
