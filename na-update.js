/* NEW ACTION: panelni qurilmada saqlash (sw.js), «Yangi versiya tayyor» va «Aloqa yo‘q» xabarlari. 8 ta panelda ulanadi. */
(function(){
 var bars={};
 function bar(id,txt,btn,bg,close){if(bars[id]||!document.body)return;var b=document.createElement('div');b.id=id;b.setAttribute('role','status');bars[id]=b;
  b.style.cssText='position:fixed;left:12px;right:12px;bottom:84px;max-width:460px;margin:0 auto;z-index:99998;background:'+bg+';color:#fff;border-radius:14px;padding:10px 12px;display:flex;gap:10px;align-items:center;font:600 14px/1.35 system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.3)';
  var s=document.createElement('span');s.style.flex='1';s.textContent=txt;b.appendChild(s);
  var g=document.createElement('button');g.type='button';g.textContent=btn;g.style.cssText='border:0;background:#fff;color:#16233b;border-radius:10px;padding:9px 14px;font:700 14px system-ui;cursor:pointer';g.onclick=function(){location.reload()};b.appendChild(g);
  if(close){var x=document.createElement('button');x.type='button';x.setAttribute('aria-label','Yopish');x.textContent='×';x.style.cssText='border:0;background:none;color:#fff;font-size:22px;cursor:pointer';x.onclick=function(){b.remove()};b.appendChild(x)}
  document.body.appendChild(b)}
 if('serviceWorker' in navigator){
  navigator.serviceWorker.addEventListener('message',function(e){if(e.data&&e.data.na==='new-version')bar('naNewVer','Yangi versiya tayyor. Ishingizni tugatgach yangilang.','Yangilash','#16233b',true)});
  if(navigator.serviceWorker.startMessages)navigator.serviceWorker.startMessages();
  window.addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').then(function(){return navigator.serviceWorker.ready}).then(function(r){setTimeout(function(){if(r.active)r.active.postMessage({na:'keep',path:location.pathname})},5000)}).catch(function(){})})}
 /* panel qurilmadagi nusxadan ochilib, bulutga ulana olmasa — jim qolmasin (direktor/menejer/adminda o‘z banneri bor: #naSyncDown) */
 var S=window.NASync||window.NAStuSync,own=/^\/(director|manager|admin)/.test(location.pathname);
 if(S&&S.ready&&S.status&&!own)S.ready.then(function(){if(S.status()!=='error'||(S.cloud&&S.cloud()))return;
  bar('naOffline','Internet yoki server bilan aloqa yo‘q: oxirgi saqlangan ma’lumot ko‘rinib turibdi.','Qayta urinish','#b42318',false)},function(){});
})();
