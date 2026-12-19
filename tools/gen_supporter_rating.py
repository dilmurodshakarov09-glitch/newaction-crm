#!/usr/bin/env python3
"""supporter.html ichidagi window.NaRating hisoblash qismini director.html reyting modulidan qayta ko'chiradi.
Director/menejer/admin reyting hisobi o'zgarsa: python3 tools/gen_supporter_rating.py, so'ng tests/rating/run.sh."""
import re,sys
import os
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
d=open(ROOT+'director.html',encoding='utf-8').read()
b=[m for m in re.finditer(r'<script>(.*?)</script>',d,re.S) if 'supporterPenaltyBlock' in m.group(1)][0].group(1)
def cut(a,z):
    i=b.index(a); j=b.index(z,i); return b[i:j]
staffDemo=cut("const staffDemo=[","const naRealStaff=").rstrip()
realStaff=cut("const naRealStaff=","const staff=(window.NA_DEMO_OFF").rstrip()
criteria=cut("const criteria=","const noms=").rstrip()
stateTxt=cut("let state={awards:","const save=").rstrip()   # let state=...; ...??=[];
core=cut("function exitPenalty(","function ranked()").rstrip()
assert stateTxt.endswith("state.supporterRoadmapPenalties??=[];"),stateTxt[-80:]
assert stateTxt.startswith("let state=")
assert "function score(" in core and "function evidenceFor(" in core and "function partsFor(" in core

MOD=r'''window.NaRating=(function(){
 /* Eslatma: hisoblash qismi (GEN:core) director.html reytingidan aynan ko'chirilgan; tests/rating/ parity testi ikkalasini solishtiradi. */
 const key='newActionDirectorRatingDemoV1';
 const month={value:'2026-12'};
 __STAFFDEMO__
 __REALSTAFF__
 const staff=new Proxy([],{get:(t,k)=>{const a=(window.NA_DEMO_OFF&&NA_DEMO_OFF())?naRealStaff():staffDemo,v=a[k];return typeof v==='function'?v.bind(a):v},has:(t,k)=>k in((window.NA_DEMO_OFF&&NA_DEMO_OFF())?naRealStaff():staffDemo),ownKeys:()=>Reflect.ownKeys((window.NA_DEMO_OFF&&NA_DEMO_OFF())?naRealStaff():staffDemo),getOwnPropertyDescriptor:(t,k)=>{const a=(window.NA_DEMO_OFF&&NA_DEMO_OFF())?naRealStaff():staffDemo;return k==='length'?{value:a.length,writable:true,enumerable:false,configurable:false}:Object.getOwnPropertyDescriptor(a,k)}});
 __CRITERIA__
 const MNAMES=['Yanvar','Fevral','Mart','Aprel','May','Iyun','Iyul','Avgust','Sentabr','Oktabr','Noyabr','Dekabr'];
 const TZD=()=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tashkent',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 const REALM=()=>Boolean(window.NA_DEMO_OFF&&NA_DEMO_OFF());
 let CUR='2026-12';const setCur=()=>{CUR=REALM()?(c=>c<'2026-12'?'2026-12':c)(TZD().slice(0,7)):'2026-12'};
 const MN=v=>MNAMES[Number(String(v).slice(5))-1]||'';
 function loadState(){__STATE__
  return state}
 let state=loadState();
 const save=()=>{};  /* supporter paneli reyting holatini yozmaydi: faqat o'qiydi */
 const DirectorStore={settings:()=>{try{return JSON.parse(localStorage.getItem('newActionDirectorSettingsDemoV1')||'{}')||{}}catch(e){return {}}}};
 __CORE__
 const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const F={m:null,b:'all',r:'all',open:null,mode:'month',pod:'all'};
 function months(){if(REALM()){const out=[];let [y,m]=CUR.split('-').map(Number);while(y>2026||(y===2026&&m>=12)){out.push([`${y}-${String(m).padStart(2,'0')}`,MNAMES[m-1]]);m--;if(m<1){m=12;y--}}return out.reverse()}return [['2026-10','Oktabr'],['2026-11','Noyabr'],['2026-12','Dekabr']]}
 const total=s=>{const p=score(s);return p.base+p.certificate};
 function filt(){return staff.filter(s=>(F.b==='all'||s.branch===F.b)&&(F.r==='all'||s.role===F.r))}
 function overall(){const keep=month.value,ms=months(),l=filt().map(s=>{const pts=ms.map(([m])=>{month.value=m;return total(s)});return{s,pts,sum:pts.reduce((a,b)=>a+b,0)}});month.value=keep;return l.sort((a,b)=>b.sum-a.sum||a.s.name.localeCompare(b.s.name))}
 const ini=n=>String(n).split(/\s+/).slice(0,2).map(x=>x[0]||'').join('').toUpperCase();
 function podium(me,monthly,all){const ms=months(),list=F.pod==='month'?monthly.map(x=>({s:x.s,pts:total(x.s)})):all.map(x=>({s:x.s,pts:x.sum})),top=list.slice(0,3),cfg=[[1,'pod-silver','🥈','p2'],[0,'pod-gold','🥇','p1'],[2,'pod-bronze','🥉','p3']],idx=list.findIndex(x=>x.s.name===me),label=F.pod==='month'?MN(F.m)+' '+F.m.slice(0,4):ms[0][1]+'dan hozirgacha';
 return `<div class="pod"><div class="pod-top"><div><h3>🔥 Kuchli uchlik</h3><small>${esc(label)} · eng ko‘p ball to‘plaganlar</small></div><div class="pod-tabs"><button type="button" data-nrpod="month" class="${F.pod==='month'?'on':''}">Shu oy</button><button type="button" data-nrpod="all" class="${F.pod==='all'?'on':''}">Umumiy</button></div></div>${top.length?`<div class="pod-stage">${cfg.filter(c=>top[c[0]]).map(([i,cl,m,pc])=>{const x=top[i];return `<div class="pod-col ${pc}"><div class="pod-av ${cl}">${i===0?'<span class="pod-crown">👑</span>':''}${esc(ini(x.s.name))}</div><div class="pod-name">${esc(x.s.name)}</div><div class="pod-meta">${esc(x.s.role)} · ${esc(x.s.branch)}</div><div class="pod-block ${cl}"><span>${m}</span><b>${x.pts}</b><small>ball</small></div></div>`}).join('')}</div>`:'<div class="pod-empty">Reyting uchun xodim yo‘q.</div>'}${idx>=0?`<div class="pod-you"><span>Siz <b>${idx+1}-o‘rindasiz</b> · ${list[idx].pts} ball</span><span>${idx===0?'Siz yetakchisiz! Marrani ushlab qoling 💪':`Bir pog‘ona yuqoriga ${list[idx-1].pts-list[idx].pts+1} ball yetmaydi${idx>2?' · uchlikka '+(top[2].pts-list[idx].pts+1)+' ball':''}`}</span></div>`:'<div style="height:22px"></div>'}</div>`}
 function html(me){setCur();state=loadState();const ms=months();if(!ms.some(x=>x[0]===F.m))F.m=CUR;month.value=F.m;const rows=filt().sort((a,b)=>total(b)-total(a)||a.name.localeCompare(b.name)),all=overall(),monthly=rows.map(s=>({s}));month.value=F.m;
 const sel=(id,v,opts)=>`<label>${id[0]}<select data-nr="${id[1]}">${opts.map(([k,l])=>`<option value="${esc(k)}" ${k===v?'selected':''}>${esc(l)}</option>`).join('')}</select></label>`;
 const mode=F.mode||'month';
 const body=mode==='all'?`<p class="sp-hint">O‘quv yili boshidan (${esc(ms[0][1])}dan) har oy to‘plangan ballar yig‘indisi. Filial va lavozim filtri amal qiladi.</p><div class="nr-list">${all.map((x,i)=>{const mine=x.s.name===me;return `<article class="nr-card ${mine?'me':''}"><div class="nr-head"><span class="nr-pl rank-${i<3?i+1:0}">${i+1}</span><span class="nr-nm"><b>${esc(x.s.name)}${mine?' · siz':''}</b><small>${esc(x.s.role)} · ${esc(x.s.branch)}</small></span><span class="nr-sc">${x.sum}</span></div><div class="nr-months">${ms.map(([,n],k)=>`<span>${n} <b>${x.pts[k]}</b></span>`).join('')}</div></article>`}).join('')||'<p class="mm-empty">Xodim topilmadi.</p>'}</div>`
 :`<p class="sp-hint">Oylik 100 ballik baholash. B2 sertifikat +2, C1 +4 alohida qo‘shiladi. Menejer va marketing jamoasi qatnashmaydi.</p><div class="nr-list">${rows.map((s,i)=>{month.value=F.m;const p=score(s),parts=partsFor(s),names=criteria[s.role],mine=s.name===me,op=F.open===s.id;return `<article class="nr-card ${mine?'me':''}"><button type="button" class="nr-head" data-nrop="${s.id}"><span class="nr-pl rank-${i<3?i+1:0}">${i+1}</span><span class="nr-nm"><b>${esc(s.name)}${mine?' · siz':''}</b><small>${esc(s.role)} · ${esc(s.branch)}</small></span><span class="nr-sc">${total(s)}</span></button><div class="nr-bar"><i style="width:${p.base}%"></i></div>${op?`<div class="nr-det">${parts.map((v,k)=>`<div><span>${esc(names[k][0])}</span><b>${v} / ${names[k][1]}</b></div>`).join('')}<div><span>Sertifikat bonusi</span><b>${p.certificate?'+'+p.certificate:'—'}</b></div></div>${mine?`<ul class="nr-ev" style="margin:8px 0 0;padding-left:18px;font-size:12px;line-height:1.45;color:#5b6b85">${parts.map((v,k)=>`<li><b>${esc(names[k][0])}:</b> ${esc(evidenceFor(s,k,parts))}</li>`).join('')}</ul>`:''}`:''}</article>`}).join('')||'<p class="mm-empty">Bu filtr bo‘yicha xodim topilmadi.</p>'}</div>`;
 return `<div class="nr-filters">${mode==='month'?sel(['Oy','m'],F.m,ms.slice().reverse().map(([k,n])=>[k,n+' '+k.slice(0,4)+(k===CUR?'':' · yakunlangan')])):''}${sel(['Ko‘rinish','b'],F.b,[['all','Umumiy reyting'],['26-mikrorayon','26-mikrorayon'],['21-mikrorayon','21-mikrorayon']])}${sel(['Lavozim','r'],F.r,[['all','Barcha lavozimlar'],['O‘qituvchi','O‘qituvchi'],['Administrator','Administrator'],['Supporter','Supporter']])}</div>${podium(me,monthly,all)}<div class="sp-seg nr-mode"><button data-nrmode="month" class="${mode==='month'?'on':''}">Oylik reyting</button><button data-nrmode="all" class="${mode==='all'?'on':''}">Umumiy (o‘quv yili)</button></div>${body}`}
 function bind(root,again){root.addEventListener('change',e=>{const k=e.target.dataset&&e.target.dataset.nr;if(k){F[k]=e.target.value;F.open=null;again()}});root.addEventListener('click',e=>{const pd=e.target.closest('[data-nrpod]');if(pd){F.pod=pd.dataset.nrpod;again();return}const md=e.target.closest('[data-nrmode]');if(md){F.mode=md.dataset.nrmode;again();return}const b=e.target.closest('[data-nrop]');if(b){const id=Number(b.dataset.nrop);F.open=F.open===id?null:id;again()}})}
 return{html,bind}})();'''
out=(MOD.replace('__STAFFDEMO__',staffDemo).replace('__REALSTAFF__',realStaff).replace('__CRITERIA__',criteria).replace('__STATE__',stateTxt).replace('__CORE__',core))
print(len(out))
# supporter.html ichiga joylash
p=ROOT+'supporter.html'; t=open(p,encoding='utf-8').read()
i=t.index('<script>window.NaRating=(function(){'); j=t.index('</script>',i)
assert t[i+8:j].rstrip().endswith('return{html,bind}})();'),t[j-80:j]
t=t[:i+8]+out+t[j:]
open(p,'w',encoding='utf-8').write(t); print('supporter.html yangilandi')
