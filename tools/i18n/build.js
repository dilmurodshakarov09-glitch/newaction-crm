/* Lug'at yasaydi: tr/*.txt + extra.txt → /i18n-ru.js, /i18n-kaa.js
   node tools/i18n/build.js
   tr qatori: indeks|ruscha|qoraqalpoqcha (indeks — todo.json); matndagi tik chiziq ¦ bilan yoziladi.
   extra.txt / tr/*.kv: o'zbekcha|ruscha|qoraqalpoqcha (yangi matnlar shu yerga qo'shiladi, ustunroq); '<' boshida — chapida, '>' oxirida — o'ngida ism/son bo'lishi mumkin. */
const fs=require('fs'),P=require('path'),{SPLIT,EDGE}=require('./norm.js'),D=__dirname,R=P.join(D,'../..');
const nk=s=>s.replace(/[’ʻ'`´]/g,'‘').replace(/\s+/g,' ').trim(),un=s=>s==='∅'?'\u200b':s.replace(/¦/g,'|');/* ∅ — bo'sh tarjima */
const todo=require('./todo.json'),T=new Map(),XF=new Map(),bad=[];
for(const f of fs.readdirSync(P.join(D,'tr')).sort())for(const l of fs.readFileSync(P.join(D,'tr',f),'utf8').split('\n')){if(!l.trim())continue;const a=l.split('|');if(a.length!==3||!todo[+a[0]]){bad.push(f+': '+l);continue}T.set(nk(todo[+a[0]].t),[un(a[1]),un(a[2])])}
for(const l of fs.readFileSync(P.join(D,'extra.txt'),'utf8').split('\n')){if(!l.trim()||l[0]==='#')continue;const a=l.split('|');if(a.length!==3){bad.push('extra: '+l);continue}let k=a[0],fl=0;if(k[0]==='<'){fl|=3;k=k.slice(1)}if(/>$/.test(k)){fl|=12;k=k.slice(0,-1)}k=nk(un(k));if(fl)XF.set(k,fl);T.set(k,[un(a[1]),un(a[2])])}
// chetida o'zgaruvchi bo'lgan o'zaklar: 1 — chapda probel bilan, 2 — chapda yopishgan, 4 — o'ngda probel/belgi bilan, 8 — o'ngda yopishgan
const F=new Map(XF);
for(const x of require('./all.json'))for(const seg of x.t.split(SPLIT)){if(!seg)continue;const m=EDGE.exec(seg);if(!m)continue;const k=nk(m[2]);if(!T.has(k))continue;let b=F.get(k)||0;
 if(m[1].includes('{}'))b|=/\}$/.test(m[1])?2:1;if(m[3].includes('{}'))b|=/^\{/.test(m[3])?8:4;if(b)F.set(k,b)}
const warn=[];
['ru','kaa'].forEach((lang,li)=>{const e={},p=[],b={};
 for(const [k,v] of T){const t=v[li];if(!t)continue;const h=(k.match(/\{\}/g)||[]).length,h2=(t.match(/\{\d?\}/g)||[]).length;if(h!==h2)warn.push(lang+' «'+k+'» → «'+t+'»');
  if(h)p.push([k,t,F.get(k)||0]);else{e[k]=t;if(F.get(k))b[k]=F.get(k)}}
 fs.writeFileSync(P.join(R,'i18n-'+lang+'.js'),'/* tools/i18n/build.js yasaydi — qo‘lda o‘zgartirmang */\nwindow.NA_I18N_D='+JSON.stringify({e,p,b})+';\nwindow.NA_I18N_GO&&NA_I18N_GO();\n');
 console.log(lang,Object.keys(e).length,'ta matn,',p.length,'ta qolip,',Math.round(fs.statSync(P.join(R,'i18n-'+lang+'.js')).size/1024)+' KB')});
if(bad.length)console.log('XATO qatorlar',bad.length,bad.slice(0,10));if(warn.length)console.log('{} soni mos emas:\n'+warn.join('\n'));
