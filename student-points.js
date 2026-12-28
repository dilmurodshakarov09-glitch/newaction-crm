/* O‘quvchi reyting ballari (director/manager/admin): kunma-kun va oy jami. Qoida serverdagi app_private.rating_rows bilan bir xil:
   ingliz tili — birinchi urinishlar (workId bo‘lsa ustoz bahosi, max dan oshmaydi) + examRating (0–35), Multilevel Turbo ×0.5;
   2027-01 dan 10 ballik tizim — lesson-ball.js (NABall): har dars qismi 1–10, ustoz bali 0–10;
   Kids/Rus/Turk — ustozning kunlik ballari (newActionKidsV1.daily). Faqat o‘qiydi, hech narsa yozmaydi. */
window.NAPts=window.NAPts||(function(){
 var K={app:'newActionStudentAppV1',works:'newActionStudentWorksV1',word:'newActionWordTestV1',kids:'newActionKidsV1',out:'newActionStudentOutcomesV1'},src=null,idx=null,raw=null,exr=null,memo={},wsc={},tpc={};
 var num=function(v){if(v===null||v===undefined||v==='')return null;v=Number(v);return isFinite(v)?v:null},r1=function(n){return Math.round(n*100)/100};
 function tk(at){var d=new Date(at);return isNaN(d)?'':new Date(d.getTime()+5*36e5).toISOString().slice(0,10)}/* Toshkent sanasi */
 function add(pid,g,date,p,t){var k=pid+'|'+g,a=idx[k]=idx[k]||{},c=a[date]=a[date]||{p:0,n:0,it:[]};c.p+=p;c.n++;c.it.push(t+': '+r1(p))}
 function build(){var a=NA_RO(K.app),w=NA_RO(K.works),o=NA_RO(K.out);if(src&&src[0]===a&&src[1]===w&&src[2]===o)return;src=[a,w,o];idx={};raw={};exr={};memo={};
  var ws={};(Array.isArray(w.items)?w.items:[]).forEach(function(x){var n=x&&num(x.score);if(n!==null&&n!==undefined)ws[x.id]=n});wsc=ws;
  var u=a.u||{};Object.keys(u).forEach(function(pid){((u[pid]||{}).attempts||[]).forEach(function(x){if(x&&x.group){var rk=pid+'|'+x.group;(raw[rk]=raw[rk]||[]).push(x)}if(!x||!x.first||!x.group||!x.month)return;
   var d=tk(x.at);if(d.slice(0,7)!==x.month)d=x.month+'-01';/* oy — urinishda yozilgani (reyting ham shundan) */
   var s=x.workId&&ws[x.workId]!==undefined?Math.min(num(x.max)||10,ws[x.workId]):(num(x.score)||0);add(pid,x.group,d,s,(x.mod?x.mod+'-modul ':'')+x.sec)})});
  (Array.isArray(o.examRating)?o.examRating:[]).forEach(function(x){var n=x&&num(x.pts);if(n===null||n===undefined||!x.date)return;var ek=String(x.studentId)+'|'+x.group;(exr[ek]=exr[ek]||[]).push({d:String(x.date).slice(0,10),p:NABall.cap(n,x.date),l:x.lesson});add(String(x.studentId),x.group,String(x.date).slice(0,10),NABall.cap(n,x.date),x.lesson?'Dars bali':'Imtihon kuni')})}
 var man=function(g){return !!g&&['Kids','Rus tili','Turk tili'].indexOf(g.direction)>=0},
  adv=function(g){var c=String(g&&g.course||'').trim().toLowerCase();return !man(g)&&(/^individual\b/.test(c)&&g.level==='Erkin mavzu'||c.indexOf('upper')===0||c==='multilevel'||c.indexOf('ielts')===0)},
  rf=function(g){return !man(g)&&/^multilevel\s*turbo/.test(String(g&&g.course||'').trim().toLowerCase())?.5:1};
 var sc=function(x){return x.workId&&wsc[x.workId]!==undefined?Math.min(num(x.max)||10,wsc[x.workId]):(num(x.score)||0)};
 function topics(g){var ev=(window.DirectorStore&&DirectorStore.data.events)||[],c=tpc[g.name];if(!c||c.n!==ev.length||Date.now()-c.at>1500)c=tpc[g.name]={n:ev.length,at:Date.now(),t:NABall.topicsOf(ev,g.name)};return c.t}
 function exs(pid,g,m){return(exr[pid+'|'+g.name]||[]).filter(function(x){return x.d.slice(0,7)===m})}
 /* 2027-01 dan: ball dars sanasida (lesson-ball.js) */
 function days10(pid,g,m){var out={},f=NABall.rf(g),d=NABall.days(raw[pid+'|'+g.name],sc,g,m,topics(g));
  Object.keys(d).forEach(function(x){out[x]={p:d[x].b,n:d[x].n,it:d[x].ps.map(function(q){return q.m+'-modul '+(q.p===2?'c/d':'a/b')+': '+r1(q.sum)+' / 35'}).concat(d[x].it)}});
  exs(pid,g,m).forEach(function(x){var c=out[x.d]=out[x.d]||{p:0,n:0,it:[]};c.p=r1(c.p+x.p*f);c.n++;c.it.push((x.l?'Dars bali: ':'Imtihon kuni: ')+x.p)});return out}
 /* «Modul bali»: modul bo‘yicha skill ballari (NaStu.score qoidasi) — [6 skill], jami 70 dan */
 var SN=['Grammar','Exercises','Speaking','Listening','Reading','Writing'],LV=['Beginner','Elementary','Pre-Intermediate','Intermediate'];
 function mod(pid,g,m){build();var h=NABall.turbo(g)||/^individual\b/i.test(String(g.course||'').trim()),lv=h?Math.max(0,LV.indexOf(g.level)):LV.findIndex(function(x){return String(g.course||'').trim().toLowerCase().indexOf(x.toLowerCase())===0}),
   A=(raw[pid+'|'+g.name]||[]).filter(function(a){return Number(a.mod)===m&&(!h||(Number(a.lv)||0)===lv)}),mx=function(k){var l=A.filter(function(a){return a.sec===k}).map(sc);return l.length?Math.max.apply(null,l):null};
  var w=((NA_RO(K.word).u||{})[pid]||{})[Math.max(0,lv)+'|'+m],v=SN.map(function(s){var a=mx(s+' 1'),b=mx(s+' 2'),x=a===null&&b===null?mx(s):(a||0)+(b||0);return x===null?null:s==='Exercises'?Math.min(20,x+(w&&w.passed&&w.bonus!==false?2:0)):x});
  return{v:v,t:r1(v.reduce(function(q,x){return q+(x||0)},0))}}
 /* {sana:{p,n,it}} — shu oy */
 function days(pid,g,m){var out={};if(!g)return out;pid=String(pid);
  if(man(g)){var dl=(NA_RO(K.kids).daily||{})[pid]||{};Object.keys(dl).forEach(function(d){var v=num(dl[d]);if(v!==null&&d.slice(0,7)===m)out[d]={p:NABall.on(m)?NABall.cap(v,d):v,n:1,it:['Ustoz bahosi: '+v]}});return out}
  build();if(NABall.on(m))return days10(pid,g,m);var a=idx[pid+'|'+g.name]||{},f=rf(g);Object.keys(a).forEach(function(d){if(d.slice(0,7)===m)out[d]={p:r1(a[d].p*f),n:a[d].n,it:a[d].it}});return out}
 function total(pid,g,m){if(g&&!man(g)&&NABall.on(m)){build();var k=pid+'|'+g.name+'|'+g.course+'|'+g.level+'|'+m;if(memo[k]===undefined)memo[k]=r1(NABall.total(raw[pid+'|'+g.name],sc,g,m)+exs(String(pid),g,m).reduce(function(t,x){return t+x.p},0)*NABall.rf(g));return memo[k]}
  var d=days(pid,g,m),s=0;Object.keys(d).forEach(function(k){s+=d[k].p});return r1(s)}
 function of(e){if(!e)return 0;var S=window.DirectorStore;return total(e.personId,S.group(e.group),S.today().slice(0,7))}
 return{days:days,mod:mod,SN:SN,total:total,of:of,manual:man,adv:adv,rf:rf,keys:[K.app,K.works,K.kids,K.out]}})();
