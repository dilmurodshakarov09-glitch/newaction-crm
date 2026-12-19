/* "Ilovani o'rnatish" tugmasi (Android: bir bosishda; iPhone: ko'rsatma). Yopilsa, 14 kun ko'rsatilmaydi. */
(function(){
 if(window.matchMedia('(display-mode: standalone)').matches||navigator.standalone)return;
 var K='naPwaHideUntil';try{if(Number(localStorage.getItem(K)||0)>Date.now())return}catch(e){}
 var ev=null,ua=navigator.userAgent||'',ios=/iphone|ipad|ipod/i.test(ua)&&!window.MSStream,safari=/safari/i.test(ua)&&!/crios|fxios|edgios/i.test(ua);
 function hide(){try{localStorage.setItem(K,String(Date.now()+14*864e5))}catch(e){}var b=document.getElementById('naPwaBar');if(b)b.remove()}
 function bar(html,onclick){if(document.getElementById('naPwaBar'))return;var b=document.createElement('div');b.id='naPwaBar';
  b.style.cssText='position:fixed;left:12px;right:12px;bottom:12px;z-index:99999;background:#16233b;color:#fff;border-radius:14px;padding:11px 14px;display:flex;gap:10px;align-items:center;font:600 14px system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.3)';
  b.innerHTML='<span style="flex:1">'+html+'</span>'+(onclick?'<button id="naPwaGo" style="border:0;background:#fff;color:#16233b;border-radius:10px;padding:8px 14px;font:700 14px system-ui;cursor:pointer">O‘rnatish</button>':'')+'<button id="naPwaX" aria-label="Yopish" style="border:0;background:none;color:#cbd5e1;font-size:20px;cursor:pointer">×</button>';
  document.body.appendChild(b);document.getElementById('naPwaX').onclick=hide;if(onclick)document.getElementById('naPwaGo').onclick=onclick}
 window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();ev=e;bar('📲 Ilovani telefoningizga o‘rnating',function(){ev.prompt();ev.userChoice.finally(function(){ev=null;var b=document.getElementById('naPwaBar');if(b)b.remove()})})});
 window.addEventListener('appinstalled',function(){var b=document.getElementById('naPwaBar');if(b)b.remove()});
 if(ios&&safari)window.addEventListener('load',function(){setTimeout(function(){bar('📲 O‘rnatish: <b>Ulashish</b> (⬆︎) → <b>Bosh ekranga qo‘shish</b>')},1500)});
})();
