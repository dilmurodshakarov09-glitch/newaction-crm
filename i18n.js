/* NEW ACTION CRM · interfeys tili: O‘zbekcha / Русский / Qaraqalpaqsha (2026-12-28, Dilmurod).
   Panel kodi o‘zbekcha qoladi; ru/kaa tanlansa ekrandagi matn shu yerda almashtiriladi (lug‘at: i18n-ru.js, i18n-kaa.js ← tools/i18n).
   Tarjima qilinmaydi: ismlar, guruh nomlari, izohlar, dars matnlari — lug‘atda yo‘q matn o‘z holicha qoladi; [data-noi18n] ichiga umuman tegilmaydi.
   Kod ekrandan matn o‘qisa (textContent) asl o‘zbekcha matnni oladi — mantiq tilga bog‘liq emas. Tanlov shu qurilmada (naUiLang). */
(function(){
'use strict';
var KEY='naUiLang',L='uz',W=window,DOC=document;
try{var v=localStorage.getItem(KEY);if(v==='ru'||v==='kaa')L=v}catch(e){}
var NAMES=[['uz','O‘zbekcha','UZ'],['ru','Русский','RU'],['kaa','Qaraqalpaqsha','QQ']];
var API=W.NAI18n={lang:L,set:function(l){try{localStorage.setItem(KEY,l)}catch(e){}location.reload()},t:function(s){return s}};
if(L!=='uz'){DOC.documentElement.lang=L;if(DOC.readyState==='loading')DOC.write('<script charset="utf-8" src="/i18n-'+L+'.js"><\/script>')}
/* ——— til tanlash tugmasi ——— */
var CSS='.na-lang{position:relative;display:inline-flex;align-items:center;gap:4px;flex:none;height:36px;padding:0 10px;border:1px solid #d5deea;border-radius:12px;background:#fff;color:#22355a;font:700 13px/1 Inter,"Segoe UI",Arial,sans-serif;cursor:pointer;box-sizing:border-box}.na-lang select{position:absolute;inset:0;width:100%;height:100%;min-width:0;margin:0;opacity:0;cursor:pointer;font-size:16px}.na-lang:focus-within{outline:2px solid #2446b8;outline-offset:1px}.na-lang-login{display:flex;justify-content:center;gap:6px;margin:14px 0 0;flex-wrap:wrap}.na-lang-login button{all:unset;box-sizing:border-box;padding:8px 12px;border-radius:10px;border:1px solid #d5deea;background:#fff;color:#4a5a78;font:600 13px/1 Inter,"Segoe UI",Arial,sans-serif;cursor:pointer}.na-lang-login button.on{background:#22355a;border-color:#22355a;color:#fff}.na-lang-login button:focus-visible{outline:2px solid #2446b8}@media(max-width:480px){.na-lang{padding:0 8px}.na-lang i{display:none}header.top .na-lang{height:34px;border-radius:10px}header.top #crumb{display:none}}.na-lang i{font-style:normal}#auth-overlay{grid-template-columns:minmax(0,auto)}@media print{.na-lang,.na-lang-login{display:none}}';
/* sarlavha: [idish, qaysi elementdan oldin] — birinchi topilgani */
var HEAD=[['.top-actions','button'],['.head-right','button'],['.mobile-header','.mm-bell'],['header.top','.bell,button:not(.hback)'],['.top','#mb-logout']],LOGIN='.auth-card,.login-card,[data-na-lang]';
function pick(){var s=DOC.createElement('label');s.className='na-lang';s.setAttribute('data-noi18n','');s.title='Til · Язык · Til';var c=NAMES.filter(function(n){return n[0]===L})[0];
 s.innerHTML='<span aria-hidden="true"><i>🌐 </i>'+c[2]+'</span><select aria-label="Til / Язык">'+NAMES.map(function(n){return '<option value="'+n[0]+'"'+(n[0]===L?' selected':'')+'>'+n[1]+'</option>'}).join('')+'</select>';
 s.querySelector('select').addEventListener('change',function(e){e.stopPropagation();API.set(e.target.value)});return s}
function row(){var d=DOC.createElement('div');d.className='na-lang-login';d.setAttribute('data-noi18n','');d.innerHTML=NAMES.map(function(n){return '<button type="button" data-l="'+n[0]+'" class="'+(n[0]===L?'on':'')+'">'+n[1]+'</button>'}).join('');
 d.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;e.preventDefault();e.stopPropagation();if(b.dataset.l!==L)API.set(b.dataset.l)});return d}
function place(){if(!DOC.body)return;
 if(!DOC.querySelector('.na-lang'))for(var i=0;i<HEAD.length;i++){var h=DOC.querySelector(HEAD[i][0]);if(!h)continue;var b=null;[].some.call(h.children,function(c){if(c.matches(HEAD[i][1])){b=c;return true}});h.insertBefore(pick(),b);break}
 [].forEach.call(DOC.querySelectorAll(LOGIN),function(c){if(!c.querySelector('.na-lang-login'))c.appendChild(row())})}
function start(){var st=DOC.createElement('style');st.textContent=CSS;(DOC.head||DOC.documentElement).appendChild(st);place();setInterval(place,1200)}
if(DOC.readyState==='loading')DOC.addEventListener('DOMContentLoaded',start);else start();
if(L==='uz')return;

/* ——— tarjima ——— bo‘lish qoidasi tools/i18n/norm.js bilan bir xil ——— */
var LET='A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ',SPLIT;
try{SPLIT=new RegExp('(\\s·\\s|\\s—\\s|(?<=[.!?…:;])\\s+|\\s→\\s|\\n)')}catch(e){SPLIT=/(\s·\s|\s—\s|\s→\s|\n)/}
var EDGE=new RegExp('^([^'+LET+'‘]*)([\\s\\S]*?)([^'+LET+'À-ɏ‘’ʻ\']*)$'),HAS=new RegExp('['+LET+']{2}'),ISL=new RegExp('['+LET+'À-ɏ‘]');
var E=null,B=null,P=null,cache=new Map(),segc=new Map();
function nk(s){return s.replace(/[’ʻ'`´]/g,'‘').replace(/\s+/g,' ').trim()}
function own(o,k){return Object.prototype.hasOwnProperty.call(o,k)}
function load(){var D=W.NA_I18N_D;if(!D)return false;E=D.e;B=D.b;
 P=D.p.map(function(x){var a=x[0].split('{}'),big='',b=x[2];a.forEach(function(s){if(s.trim().length>big.length)big=s.trim()});
  return{big:big,t:x[1],n:a.length-1,l:b&3,r:b&12,src:a.map(function(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}).join('(.+?)'),re:null}});return true}
/* o‘zgaruvchi o‘rni: ism (har so‘zi bosh harfdan yoki raqamli) yoki o‘zi tarjimasi bor matn bo‘lsin */
function namey(s){return !s.split(/\s+/).some(function(w){w=w.replace(/^[^A-Za-zА-Яа-яЁё]+/,'');return w.length>1&&/^[a-zа-яё]/.test(w)&&!/\d/.test(w)})}
function hole(s){var x=whole(s);if(x!=null)return x;return namey(s)?s:null}
function whole(s){/* chetki belgilarsiz aniq moslik */if(!HAS.test(s))return s;var m=EDGE.exec(s);if(!m)return null;var k=nk(m[2]);return own(E,k)?m[1]+E[k]+m[3]:null}
function affix(k){var i,s,b,h,n=k.length;if(n>220)return null;
 for(i=1;i<n-1;i++){s=k.slice(i);if(own(B,s)){b=B[s];if(ISL.test(k[i-1])||/\d/.test(k[i-1])?!(b&2):!(b&3))continue;h=hole(k.slice(0,i));if(h!=null)return h+(/\s$/.test(h)||!/^—/.test(E[s])?'':' ')+E[s]}}
 for(i=n-1;i>1;i--){s=k.slice(0,i).replace(/\s+$/,'');if(own(B,s)){b=B[s];if(ISL.test(k[i])&&k[i-1]!==' '?!(b&8):!(b&12))continue;h=hole(k.slice(s.length));if(h!=null)return E[s]+h}}return null}
function tmpl(k){for(var i=0;i<P.length;i++){var p=P[i];if(p.big&&k.indexOf(p.big)<0)continue;if(!p.re)p.re=new RegExp('^'+(p.l?'(?:(.*?[^'+LET+'])??)':'()')+p.src+(p.r?'(?:([^'+LET+'].*)?)':'()')+'$');
  var m=p.re.exec(k);if(!m)continue;var c=m.slice(2,2+p.n),z=0,ok=true;c=c.map(function(x){var h=hole(x);if(h==null)ok=false;return h});var pre=m[1]||'',post=m[2+p.n]||'';if(pre&&(pre=hole(pre))==null||post&&(post=hole(post))==null||!ok)continue;
  return pre+p.t.replace(/\{(\d?)\}/g,function(_,d){return d?c[+d]:c[z++]})+post}return null}
var MG={'января':'январь','февраля':'февраль','марта':'март','апреля':'апрель','мая':'май','июня':'июнь','июля':'июль','августа':'август','сентября':'сентябрь','октября':'октябрь','ноября':'ноябрь','декабря':'декабрь'};
var MR=new RegExp('(\\d)-('+Object.keys(MG).join('|')+')','g');
var DEL=/(\d[\d\s.,:%–-]*|[,()|«»"“”+\/;]| – | - )/;
function pieces(k){var a=k.split(DEL);if(a.length<2)return null;var any=false,ok=true,r=a.map(function(x){if(!HAS.test(x)&&!own(E,nk(x)))return x;var m=/^(\s*-?)([\s\S]*?)(\s*)$/.exec(x),t=whole(m[2]);if(t==null)t=affix(nk(m[2]));if(t!=null){any=true;if(L==='ru'&&MG[t]&&m[1].trim()==='-')return ' '+t+m[3];return m[1]+t+m[3]}if(!namey(x))ok=false;return x});return any&&ok?r.join(''):null}
function seg(s){var c=segc.get(s);if(c!==undefined)return c;var m=EDGE.exec(s),r=s;if(m&&m[2]){var k=nk(m[2]),t=own(E,k)?E[k]:null;
  if(t==null)t=tmpl(k);if(t==null)t=affix(k);if(t==null)t=pieces(k);if(t==null&&k.length>2&&!/[a-zа-яё]/.test(k)){/* kodda bosh harfga aylantirilgan matn */var lo=k.toLowerCase(),up=lo.charAt(0).toUpperCase()+lo.slice(1);t=own(E,up)?E[up]:own(E,lo)?E[lo]:null;if(t!=null)t=(L==='kaa'?t.replace(/ı/g,'Í'):t).toUpperCase()}
  if(t!=null){var h=m[1];if(L==='ru'&&MG[t]){if(/\d-?\s*$/.test(h))h=h.replace(/(\d)-\s*$/,'$1 ');else t=MG[t]}/* 28 декабря, lekin «декабрь, 2026» */r=h+t+m[3]}}
 if(segc.size>20000)segc.clear();segc.set(s,r);return r}
function tr(s){if(!s||s.length>4000||!HAS.test(s))return s;var c=cache.get(s);if(c!==undefined)return c;var r=s.split(SPLIT).map(function(x){return !x||SPLIT.test(x)&&!HAS.test(x)?x:seg(x)}).join('');if(L==='ru')r=r.replace(MR,'$1 $2');
 if(cache.size>20000)cache.clear();cache.set(s,r);return r}
API.t=function(s){return E?tr(String(s)):s};

var REC=new WeakMap(),AREC=new WeakMap(),SKIP='[data-noi18n],script,style,textarea,noscript,code,pre,.opt,.pass,.ci',ATT=['placeholder','title','aria-label','alt','data-label'];
var td=Object.getOwnPropertyDescriptor(Node.prototype,'textContent'),cd=Object.getOwnPropertyDescriptor(CharacterData.prototype,'data');
var data=function(n){return cd.get.call(n)},orig=function(n){var r=REC.get(n),d=data(n);return r&&r.t===d?r.o:d};
/* kod o‘qiydigan matn — asl o‘zbekcha */
Object.defineProperty(Node.prototype,'textContent',{configurable:true,enumerable:td.enumerable,set:td.set,get:function(){
 var t=this.nodeType;if(t===3)return orig(this);if(t!==1&&t!==11)return td.get.call(this);if(!this.firstChild)return '';
 var w=DOC.createTreeWalker(this,4),s='',n;while(n=w.nextNode())s+=orig(n);return s}});
var od=Object.getOwnPropertyDescriptor(HTMLOptionElement.prototype,'text');if(od&&od.get)Object.defineProperty(HTMLOptionElement.prototype,'text',{configurable:true,enumerable:od.enumerable,set:od.set,get:function(){return this.textContent.replace(/\s+/g,' ').trim()}});
/* bir so‘z — ikki ma’no: jadval/lid tabidagi Kirish/Chiqish (o‘quvchi kirimi/chiqimi) tugmadagi «kirish/chiqish»dan boshqa */
function ctx(p,d){var k=d.trim();var q=(k==='Kirish'||k==='Chiqish')?'th,[data-lead-tab]':k==='Oylik'?'[class^="ax-"],#m-report-type':'';return q&&p&&p.closest(q)&&own(E,'@'+k)?d.replace(k,E['@'+k]):null}
function text(n){var d=data(n),r=REC.get(n);if(r&&r.t===d)return;if(!HAS.test(d))return;var p=n.parentNode;
 if(p&&p.nodeName==='OPTION'&&!p.hasAttribute('value'))p.setAttribute('value',td.get.call(p).replace(/\s+/g,' ').trim());
 var t=ctx(p,d)||tr(d);if(t===d)return;REC.set(n,{o:d,t:t});cd.set.call(n,t)}
function attrs(el){for(var i=0;i<ATT.length;i++){var a=ATT[i],v=el.getAttribute(a);if(!v||a==='aria-label'&&el.nodeName==='NAV')continue;/* kod menyuni nav[aria-label=…] bilan topadi */var m=AREC.get(el);if(m&&m[a]===v)continue;var t=tr(v);if(t===v)continue;if(!m)AREC.set(el,m={});m[a]=t;el.setAttribute(a,t)}
 if(el.nodeName==='INPUT'&&/^(button|submit|reset)$/.test(el.type)){var b=el.getAttribute('value');if(b){var z=tr(b);if(z!==b)el.setAttribute('value',z)}}}
function walk(root){if(root.nodeType===3){text(root);return}if(root.nodeType!==1||root.matches(SKIP))return;attrs(root);
 var w=DOC.createTreeWalker(root,5,{acceptNode:function(n){return n.nodeType===1&&n.matches(SKIP)?2:1}}),n;while(n=w.nextNode())n.nodeType===3?text(n):attrs(n)}
function free(n){var p=n.nodeType===1?n:n.parentElement;return p&&p.isConnected&&!p.closest(SKIP)}
function run(ms){for(var i=0;i<ms.length;i++){var m=ms[i],t=m.target;if(m.type==='childList'){if(m.addedNodes.length&&free(t))for(var j=0;j<m.addedNodes.length;j++)walk(m.addedNodes[j])}else if(free(t)){m.type==='characterData'?text(t):attrs(t)}}}
function go(){if(!load())return;var O=new MutationObserver(run);O.observe(DOC.documentElement,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:ATT});walk(DOC.documentElement)}
['alert','confirm','prompt'].forEach(function(f){var o=W[f];W[f]=function(m){var a=[].slice.call(arguments);if(E&&typeof m==='string')a[0]=tr(m);return o.apply(W,a)}});
/* lug‘at shu fayldan keyin document.write bilan yuklanadi — birinchi yozuvdayoq ishga tushsin */
var tm=setInterval(function(){if(W.NA_I18N_D){clearInterval(tm);if(!E)go()}},15);W.NA_I18N_GO=function(){if(!E)go()};
setTimeout(function(){clearInterval(tm);if(!E&&!W.NA_I18N_D){var s=DOC.createElement('script');s.src='/i18n-'+L+'.js';s.onload=function(){if(!E)go()};DOC.head.appendChild(s)}},8000);
})();
