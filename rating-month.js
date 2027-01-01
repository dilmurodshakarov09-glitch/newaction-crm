/* NARateM — xodimlar reytingi: qo'lda kiritilgan oy va oy boshi (Dilmurod, 2027-01-01). director/manager/admin.html da ulanadi.
   1) Qo'lda kiritilgan oy: `newActionRatingManualV1` = {'YYYY-MM':{at,by,rows:{regId:{p:[mezon ballari],t?:jami,wait?:1}}}}.
      Shu oyda avtomatik hisob (davomat, jarima, lid, guruh) ishlatilmaydi — ball qotgan. Ro'yxatda yo'q xodim 0; wait — ball hali
      tasdiqlanmagan («kutilmoqda»); t bo'lsa jami shu son (mezonlar yig'indisidan farq qilsa ham). Hech bir panel bu kalitni yozmaydi (SQL bilan).
   2) Oy boshi (2027-01 dan): birinchi ish kunigacha (bayram va yakshanba emas) hammada to'liq ball, keyin onlayn; joriy oyda hali
      ma'lumoti yo'q mezon to'liq hisoblanadi, oy tugagach odatdagi hisob. */
window.NARateM=(function(){
 var KEY='newActionRatingManualV1',FROM='2027-01',raw0=null,val={};
 function all(){var raw=null;try{raw=localStorage.getItem(KEY)}catch(e){}
  if(raw!==raw0){raw0=raw;val={};try{var v=JSON.parse(raw||'null');if(v&&typeof v==='object'&&!Array.isArray(v))val=v}catch(e){}}return val}
 function lim(v,max){v=Number(v);return isFinite(v)?Math.max(0,Math.min(max,v)):0}
 /* crit — lavozim mezonlari [[nom,maksimum],…]; oy qo'lda kiritilmagan bo'lsa null */
 function row(m,id,crit){var b=all()[m];if(!b||!b.rows)return null;var r=b.rows[id],z=crit.map(function(){return 0});
  if(!r)return {parts:z,base:0,none:true};if(r.wait)return {parts:z,base:0,wait:true};
  var p=crit.map(function(x,k){return lim((r.p||[])[k],x[1])});
  return {parts:p,base:lim(r.t!=null?r.t:p.reduce(function(a,b){return a+b},0),100)}}
 /* oyning birinchi ish kuni: yakshanba va bayram emas */
 function start(m,hol){var y=Number(m.slice(0,4)),n=Number(m.slice(5)),last=new Date(Date.UTC(y,n,0)).getUTCDate();
  for(var d=1;d<=last;d++){var iso=m+'-'+(d<10?'0':'')+d;if(new Date(iso+'T12:00:00Z').getUTCDay()!==0&&(hol||[]).indexOf(iso)<0)return iso}return m+'-01'}
 function live(m,today){return m>=FROM&&m===String(today).slice(0,7)}
 function full(m,today,hol){return live(m,today)&&today<start(m,hol)}
 return {KEY:KEY,FROM:FROM,row:row,start:start,live:live,full:full}
})();
