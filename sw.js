/* NEW ACTION PWA service worker: faqat oflayn ekran va ikonkalar keshlanadi.
   Sahifalar va ma'lumotlar har doim tarmoqdan olinadi (eski ma'lumot ko'rinib qolmasin). */
const V='na-pwa-v1',OFF='/offline.html',PRE=[OFF,'/pwa/student-192.png','/pwa/staff-192.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||r.mode!=='navigate')return;
 e.respondWith(fetch(r).catch(()=>caches.open(V).then(c=>c.match(OFF))))});
