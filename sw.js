/* NEW ACTION PWA service worker (2026-12-23: panellar qurilmada saqlanadi).
   Panel ochilganda qurilmadagi nusxa DARHOL beriladi, yangi versiya orqa fonda olinadi va keyingi ochilishda chiqadi
   (sahifada «Yangi versiya tayyor» tugmasi — na-update.js). Ma'lumotlar (Supabase) HECH QACHON keshlanmaydi.
   Sahifa va u ulagan /*.js fayllar birga saqlanadi va birga almashadi (eski sahifa + yangi skript aralashmasin).
   SHOSHILINCH yangilash (masalan bazadagi funksiya bilan birga o'zgargan kod): V raqamini oshiring — eski nusxalar o'chadi, hamma keyingi ochilishda tarmoqdan oladi. */
const V='na-pwa-v30',PAGES='na-pages-1',OFF='/offline.html',PRE=[OFF,'/pwa/student-192.png','/pwa/staff-192.png'];
const ON=!/^(localhost|127\.0\.0\.1)$/.test(self.location.hostname);/* testlarda (localhost) sahifa har doim fayldan */
const PG=/^\/(|director|manager|admin|teacher|student|supporter|marketing|mobilograf|staff)$/;
const dk=(path,dep)=>dep+'?p='+encodeURIComponent(path);
const deps=t=>[...new Set([...t.matchAll(/<script[^>]*\ssrc="(\/[\w.-]+\.js)"/g)].map(m=>m[1]))];
const good=r=>r&&r.ok&&!r.redirected&&r.type==='basic';
const fresh=async p=>{const r=await fetch(p,{cache:'no-cache'});if(!good(r))throw new Error(p+' '+r.status);return r};
const pageOk=r=>good(r)&&/text\/html/.test(r.headers.get('content-type')||'');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const busy={};
/* sahifa + skriptlarini tarmoqdan olib, hammasi kelgandagina birga almashtiradi. true — yangi versiya qo'yildi */
async function renew(path){
 if(busy[path])return busy[path];
 return busy[path]=(async()=>{try{
  const c=await caches.open(PAGES),r=await fresh(path);if(!pageOk(r))return false;
  const t=await r.clone().text();if(!/<\/html>\s*$/.test(t))return false;
  const D=deps(t),R=await Promise.all(D.map(fresh)),T=await Promise.all(R.map(x=>x.clone().text()));
  const old=await c.match(path);let ch=!old||await old.text()!==t;
  for(let i=0;i<D.length&&!ch;i++){const o=await c.match(dk(path,D[i]));ch=!o||await o.text()!==T[i]}
  if(!ch)return false;
  for(let i=0;i<D.length;i++)await c.put(dk(path,D[i]),R[i]);
  await c.put(path,r);return !!old}catch(e){return false}finally{delete busy[path]}})()}
async function tell(path){for(const c of await self.clients.matchAll({type:'window',includeUncontrolled:true}))if(new URL(c.url).pathname===path)c.postMessage({na:'new-version'})}
async function drop(path){const c=await caches.open(PAGES);for(const k of await c.keys()){const u=new URL(k.url);if(u.pathname===path||u.searchParams.get('p')===path)await c.delete(k)}}
/* tarjima lug'ati (/i18n-ru.js, /i18n-kaa.js): sahifa HTMLida yozilmagan, uni i18n.js qo'shadi — nusxasi darhol, yangisi fonda (keyingi ochilishda) */
const DICT=/^\/i18n-(ru|kaa)\.js$/;
async function dict(e,path){const c=await caches.open(PAGES),h=await c.match(path),n=fetch(path,{cache:'no-cache'}).then(async r=>{if(good(r))await c.put(path,r.clone());return r});
 if(!h)return n;e.waitUntil(n.catch(()=>{}));return h}
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('message',e=>{const d=e.data||{};if(!ON||d.na!=='keep'||!PG.test(d.path||''))return;
 e.waitUntil(caches.open(PAGES).then(c=>c.match(d.path)).then(o=>o||renew(d.path)))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(r.mode==='navigate'){const net=()=>fetch(r).catch(()=>caches.open(V).then(c=>c.match(OFF)));
  if(!ON||u.origin!==self.location.origin||!PG.test(u.pathname)||navigator.onLine===false){e.respondWith(net());return}
  const hit=caches.open(PAGES).then(c=>c.match(u.pathname)).catch(()=>null);
  e.respondWith(hit.then(h=>h||net()));
  e.waitUntil(hit.then(async h=>{await wait(h?4000:6000);if(await renew(u.pathname))await tell(u.pathname)}));return}
 if(ON&&u.origin===self.location.origin&&DICT.test(u.pathname)){e.respondWith(dict(e,u.pathname));return}
 if(ON&&u.origin===self.location.origin&&r.destination==='script'&&/^\/[\w.-]+\.js$/.test(u.pathname)&&!u.search&&e.clientId)
  e.respondWith((async()=>{try{const cl=await self.clients.get(e.clientId),p=cl&&new URL(cl.url).pathname;
   if(p&&PG.test(p)){const h=await (await caches.open(PAGES)).match(dk(p,u.pathname));if(h)return h}}catch(x){}return fetch(r)})())});
