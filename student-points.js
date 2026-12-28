/* O‘quvchi reyting ballari (director/manager/admin): kunma-kun va oy jami. Qoida serverdagi app_private.rating_rows bilan bir xil:
   ingliz tili — birinchi urinishlar (workId bo‘lsa ustoz bahosi, max dan oshmaydi) + examRating (0–35), Multilevel Turbo ×0.5;
   Kids/Rus/Turk — ustozning kunlik ballari (newActionKidsV1.daily). Faqat o‘qiydi, hech narsa yozmaydi. */
window.NAPts=window.NAPts||(function(){
 var K={app:'newActionStudentAppV1',works:'newActionStudentWorksV1',kids:'newActionKidsV1',out:'newActionStudentOutcomesV1'},src=null,idx=null;
 var num=function(v){if(v===null||v===undefined||v==='')return null;v=Number(v);return isFinite(v)?v:null},r1=function(n){return Math.round(n*100)/100};
 function tk(at){var d=new Date(at);return isNaN(d)?'':new Date(d.getTime()+5*36e5).toISOString().slice(0,10)}/* Toshkent sanasi */
 function add(pid,g,date,p,t){var k=pid+'|'+g,a=idx[k]=idx[k]||{},c=a[date]=a[date]||{p:0,n:0,it:[]};c.p+=p;c.n++;c.it.push(t+': '+r1(p))}
 function build(){var a=NA_RO(K.app),w=NA_RO(K.works),o=NA_RO(K.out);if(src&&src[0]===a&&src[1]===w&&src[2]===o)return;src=[a,w,o];idx={};
  var ws={};(Array.isArray(w.items)?w.items:[]).forEach(function(x){var n=x&&num(x.score);if(n!==null&&n!==undefined)ws[x.id]=n});
  var u=a.u||{};Object.keys(u).forEach(function(pid){((u[pid]||{}).attempts||[]).forEach(function(x){if(!x||!x.first||!x.group||!x.month)return;
   var d=tk(x.at);if(d.slice(0,7)!==x.month)d=x.month+'-01';/* oy — urinishda yozilgani (reyting ham shundan) */
   var s=x.workId&&ws[x.workId]!==undefined?Math.min(num(x.max)||10,ws[x.workId]):(num(x.score)||0);add(pid,x.group,d,s,(x.mod?x.mod+'-modul ':'')+x.sec)})});
  (Array.isArray(o.examRating)?o.examRating:[]).forEach(function(x){var n=x&&num(x.pts);if(n===null||n===undefined||!x.date)return;add(String(x.studentId),x.group,String(x.date).slice(0,10),Math.max(0,Math.min(35,n)),x.lesson?'Dars bali':'Imtihon kuni')})}
 var man=function(g){return !!g&&['Kids','Rus tili','Turk tili'].indexOf(g.direction)>=0},
  adv=function(g){var c=String(g&&g.course||'').trim().toLowerCase();return !man(g)&&(/^individual\b/.test(c)&&g.level==='Erkin mavzu'||c.indexOf('upper')===0||c==='multilevel'||c.indexOf('ielts')===0)},
  rf=function(g){return !man(g)&&/^multilevel\s*turbo/.test(String(g&&g.course||'').trim().toLowerCase())?.5:1};
 /* {sana:{p,n,it}} — shu oy */
 function days(pid,g,m){var out={};if(!g)return out;pid=String(pid);
  if(man(g)){var dl=(NA_RO(K.kids).daily||{})[pid]||{};Object.keys(dl).forEach(function(d){var v=num(dl[d]);if(v!==null&&d.slice(0,7)===m)out[d]={p:v,n:1,it:['Ustoz bahosi: '+v]}});return out}
  build();var a=idx[pid+'|'+g.name]||{},f=rf(g);Object.keys(a).forEach(function(d){if(d.slice(0,7)===m)out[d]={p:r1(a[d].p*f),n:a[d].n,it:a[d].it}});return out}
 function total(pid,g,m){var d=days(pid,g,m),s=0;Object.keys(d).forEach(function(k){s+=d[k].p});return r1(s)}
 function of(e){if(!e)return 0;var S=window.DirectorStore;return total(e.personId,S.group(e.group),S.today().slice(0,7))}
 return{days:days,total:total,of:of,manual:man,adv:adv,rf:rf,keys:[K.app,K.works,K.kids,K.out]}})();
