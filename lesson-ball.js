/* «Ball» — har dars uchun 10 ballik tizim (Dilmurod, 2026-12-28; 2027-01 oyidan, undan oldingi oylar eski 35 ballik tizimda qoladi).
   Beginner…Intermediate (Turbo, daraja bo‘yicha Individual ham): modulning bir qismi (a/b yoki c/d) bo‘yicha birinchi urinishlar yig‘indisi 35 dan → 1–10.
   Boshqa guruhlar: ustoz har darsga 0–10 qo‘yadi. Turbo ballari 2 ga bo‘linadi.
   Bir oydan keyin ishlangan mashq o‘tgan oyni o‘zgartirmaydi: oy bali = T(oy oxirigacha yig‘indi) − T(oy boshigacha yig‘indi).
   Server: app_private.rating_rows / ball10 (tools/sql/2026-12-lesson-ball.sql) — QOIDA IKKALASIDA BIR XIL. Test: tests/rating/lesson_ball_test.py */
window.NABall=window.NABall||(function(){
 var CUT='2027-01',LV=['Beginner','Elementary','Pre-Intermediate','Intermediate'],TB=[33,30,27,24,21,18,15,12,8,1];
 var on=function(x){return String(x||'').slice(0,7)>=CUT},max=function(x){return on(x)?10:35},r3=function(n){return Math.round(n*1000)/1000};
 function conv(n){for(var i=0;i<TB.length;i++)if(n>=TB[i])return 10-i;return 0}
 var crs=function(g){return String(g&&g.course||'').trim().toLowerCase()},eng=function(g){return !!g&&(!g.direction||g.direction==='Ingliz tili')},
  turbo=function(g){return eng(g)&&/^multilevel\s*turbo/.test(crs(g))},ind=function(g){return eng(g)&&/^individual\b/.test(crs(g))},
  adv=function(g){var c=crs(g);return eng(g)&&(c.indexOf('upper')===0||c==='multilevel'||c.indexOf('ielts')===0||ind(g)&&g.level==='Erkin mavzu')},
  level=function(g){return eng(g)&&!adv(g)},hasLv=function(g){return turbo(g)||ind(g)},rf=function(g){return turbo(g)?.5:1};
 var baseLv=function(g){var c=crs(g);return /^beginner/.test(c)?0:/^elementary/.test(c)?1:9};
 /* c/d qismida Grammar yo‘q modullar (student.html G1P): u yerda ko‘pi bilan 30 — 35 ga moslanadi */
 var short=function(lv,m,p){return p===2&&(lv===0&&(m===7||m===9)||lv===1&&(m===1||m===3||m===4||m===11))};
 function tk(at,m){var d=new Date(at),s=isNaN(d)?'':new Date(d.getTime()+5*36e5).toISOString().slice(0,10);return s.slice(0,7)===m?s:m+'-01'}
 /* dars mavzusi («3 a/b», «Elementary · 3 c/d», «2 b») → qism kaliti */
 function key(topic,g){var q=/^(?:(.+?) · )?(\d+) (a\/b|c\/d|a|b)$/.exec(String(topic||'').trim());if(!q)return'';var h=hasLv(g),lv=h?LV.indexOf(q[1]||g.level):baseLv(g);return Math.max(0,lv)+'|'+q[2]+'|'+(q[3]==='c/d'||q[3]==='b'?2:1)}
 function parts(att,score,g,m){var P={},nw=on(m),h=hasLv(g),bl=baseLv(g);
  (att||[]).forEach(function(a){if(!a||!a.first||a.group!==g.name||!a.month||a.month>m||!nw&&a.month!==m)return;var q=/^(Grammar|Exercises|Speaking|Listening|Reading|Writing)(?: ([12]))?$/.exec(a.sec||'');if(!q)return;
   var lv=h?Number(a.lv)||0:bl,p=Number(q[2])||1,mo=Number(a.mod)||0,std=q[1]==='Exercises'?10:5,mx=Number(a.max)>0?Number(a.max):std,s=Number(score(a))||0;if(nw)s=Math.max(0,Math.min(mx,s))*std/mx*(short(lv,mo,p)?35/30:1);
   var k=lv+'|'+mo+'|'+p,x=P[k]=P[k]||{k:k,m:mo,p:p,old:0,now:0,n:0,last:'',it:[]};if(a.month<m){x.old+=s;return}x.now+=s;x.n++;var d=tk(a.at,m);if(d>x.last)x.last=d;x.it.push(a.sec+': '+(Math.round((Number(score(a))||0)*10)/10))});
  return Object.keys(P).map(function(k){return P[k]}).filter(function(x){return x.n}).map(function(x){x.sum=r3(x.old+x.now);x.ball=(nw?conv(x.sum)-conv(r3(x.old)):r3(x.now))*rf(g);return x})}
 /* {sana:{b,sum,max,n,it,k}} — ball dars sanasiga yoziladi (shu oyda o‘sha qism birinchi o‘tilgan dars), dars bo‘lmasa — oxirgi ishlangan kunga. topics={sana:mavzu} */
 function days(att,score,g,m,topics){var by={},out={};Object.keys(topics||{}).sort().forEach(function(d){if(d.slice(0,7)!==m)return;var k=key(topics[d],g);if(k&&!by[k])by[k]=d});
  parts(att,score,g,m).forEach(function(x){var d=by[x.k]||x.last,c=out[d]=out[d]||{b:0,sum:0,n:0,it:[],ps:[]};c.b=r3(c.b+x.ball);c.sum=r3(c.sum+x.sum);c.n+=x.n;c.it=c.it.concat(x.it);c.ps.push(x)});return out}
 function total(att,score,g,m){return r3(parts(att,score,g,m).reduce(function(t,x){return t+x.ball},0))}
 var topicsOf=function(ev,name){var o={};(ev||[]).forEach(function(e){if(e&&e.type==='group-module'&&!e.exam&&e.group===name&&e.topic)o[e.lessonDate||e.date]=e.topic});return o};
 /* ustoz qo‘ygan ball: eski oyda 35, yangi oyda 10 dan oshmaydi */
 var cap=function(v,d){v=Number(v);return isFinite(v)?Math.max(0,Math.min(max(d),v)):0};
 return{CUT:CUT,on:on,max:max,conv:conv,level:level,adv:adv,turbo:turbo,rf:rf,key:key,parts:parts,days:days,total:total,topicsOf:topicsOf,cap:cap,
  NOTE:'33–35 → 10, 30–32 → 9, 27–29 → 8, 24–26 → 7, 21–23 → 6, 18–20 → 5, 15–17 → 4, 12–14 → 3, 8–11 → 2, 1–7 → 1'}})();
