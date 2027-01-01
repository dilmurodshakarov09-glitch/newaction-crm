/* NAPayCard — to'lov kartasi (Dilmurod, 2027-01-01). student.html: «Mening balansim»da filial kartasi, bir bosishda nusxalanadi;
   director.html: Sozlamalar → «💳 To‘lov kartasi» (har filial uchun raqam va egasi, o'zgarishlar tarixi).
   Raqam faqat serverda (app_private.pay_cards, tools/sql/2027-01-pay-card.sql): kodga, app_state'ga va localStorage'ga yozilmaydi.
   Yozish huquqini server tekshiradi — faqat direktor. Bu yerga haqiqiy karta raqamini yozmang. */
window.NAPayCard=(function(){
 var esc=function(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
 var dig=function(x){return String(x||'').replace(/\D/g,'')},g4=function(n){return dig(n).replace(/(\d{4})(?=\d)/g,'$1 ')};
 var cl=function(){try{return window.NACloud&&NACloud.available()?NACloud.client():null}catch(e){return null}};
 var NUM='font:800 clamp(19px,5.6vw,27px)/1.25 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;letter-spacing:.02em;white-space:nowrap';

 /* ---------- O'quvchi ---------- */
 var pid='',list=[],at=0,busy=false,again=null;
 function body(){if(!list.length)return '';
  return '<div class="card" style="margin-top:14px"><p style="margin:0 0 10px;font-weight:800">💳 To‘lov uchun karta</p>'+list.map(function(c,i){
   return '<div style="padding:14px;border:1px solid var(--line);border-radius:16px;background:var(--bg);'+(i?'margin-top:10px':'')+'">'+(list.length>1?'<p class="sub" style="margin:0 0 6px" data-noi18n>'+esc(c.branch)+'</p>':'')+
    '<div data-pc-num data-noi18n style="'+NUM+';-webkit-user-select:all;user-select:all;cursor:pointer">'+esc(g4(c.num))+'</div>'+
    '<p class="sub" style="margin:6px 0 12px"><span>Karta egasi:</span> <b data-noi18n style="color:var(--ink);overflow-wrap:anywhere">'+esc(c.holder)+'</b></p>'+
    '<button type="button" class="btn" data-pc-copy="'+esc(dig(c.num))+'" style="min-height:44px"><span aria-live="polite">Nusxalash</span></button></div>'}).join('')+
   '<p class="sub" style="margin:10px 0 0;font-size:12.5px">To‘lov administrator kiritgandan keyin balansda ko‘rinadi.</p></div>'}
 function boxes(){return document.querySelectorAll('[data-paycard]')}
 function load(){var c=cl();if(!c||busy||(at&&Date.now()-at<60000))return;busy=true;var me=pid;clearTimeout(again);
  var end=function(ok,rows){busy=false;if(me!==pid){at=0;load();return}
   if(!ok){at=0;again=setTimeout(function(){if(boxes().length)load()},10000);return}
   at=Date.now();var v=rows.filter(function(x){return x&&dig(x.num)});if(JSON.stringify(v)===JSON.stringify(list))return;list=v;boxes().forEach(function(e){e.innerHTML=body()})};
  Promise.resolve(c.rpc('pay_card_my',{})).then(function(r){if(r.error)end(r.error.code==='PGRST202',[]);else end(true,Array.isArray(r.data)?r.data:[])},function(){end(false)})}
 function html(id){id=String(id);if(id!==pid){pid=id;list=[];at=0}load();return body()}
 function wake(){if(boxes().length&&!document.hidden)load()}
 document.addEventListener('visibilitychange',wake);window.addEventListener('online',function(){at=0;wake()});

 function copy(t){var old=function(){var a=document.createElement('textarea');a.value=t;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:0;left:0;opacity:0;font-size:16px';document.body.append(a);a.select();a.setSelectionRange(0,t.length);var ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();return ok};
  return navigator.clipboard&&navigator.clipboard.writeText?navigator.clipboard.writeText(t).then(function(){return true},old):Promise.resolve(old())}
 document.addEventListener('click',function(e){var t=e.target.closest&&e.target.closest('[data-pc-copy],[data-pc-num]');if(!t)return;
  var b=t.matches('[data-pc-copy]')?t:t.parentNode.querySelector('[data-pc-copy]'),s=b.querySelector('span');
  copy(b.dataset.pcCopy).then(function(ok){s.textContent=ok?'Nusxalandi ✓':'Nusxalanmadi. Raqamni bosib turib nusxalang';clearTimeout(b.__t);b.__t=setTimeout(function(){s.textContent='Nusxalash'},ok?2500:6000)})});

 /* ---------- Direktor ---------- */
 var when=function(v){var d=new Date(v);if(!v||isNaN(d))return '';var p=function(n){return('0'+n).slice(-2)};return p(d.getDate())+'.'+p(d.getMonth()+1)+'.'+d.getFullYear()+' '+p(d.getHours())+':'+p(d.getMinutes())};
 var luhn=function(n){for(var s=0,i=0;i<n.length;i++){var x=+n[n.length-1-i];if(i%2){x*=2;if(x>9)x-=9}s+=x}return s%10===0};
 var err=function(r){var m=r&&r.error&&r.error.message||'';return /^(To‘lov|Filial|Karta)/.test(m)?m:'Saqlanmadi. Internetni tekshirib, qayta urinib ko‘ring.'};
 var tail=function(n){return n?'•••• '+n.slice(-4):'kiritilmagan'};
 function admin(el){var c=cl();if(!c){el.innerHTML='<p class="sg-empty">Bulut bilan aloqa yo‘q. Karta faqat bulutga saqlanadi.</p>';return}
  el.innerHTML='<p class="sg-empty">Yuklanmoqda…</p>';
  Promise.resolve(c.rpc('pay_cards_get',{})).then(function(r){if(r.error)throw r.error;paint(el,r.data)}).catch(function(){el.innerHTML='<p class="sg-empty">Karta ma’lumoti yuklanmadi.</p><button type="button" class="sg-add" data-pc-again>Qayta urinish</button>';el.querySelector('[data-pc-again]').onclick=function(){admin(el)}})}
 function paint(el,d){
  el.innerHTML='<div class="sg-info"><span>💳</span><p>Bu karta o‘quvchi panelidagi «Mening balansim» bo‘limida chiqadi, o‘quvchi raqamni bir bosishda nusxalaydi. Har bir o‘quvchi o‘z filiali kartasini ko‘radi. Kartani faqat direktor o‘zgartira oladi.</p></div>'+
   d.cards.map(function(x){return '<form class="sg-form" data-pc-form="'+esc(x.branch)+'" autocomplete="off"><div style="flex:1 0 100%;display:flex;gap:10px;flex-wrap:wrap;align-items:center"><b data-noi18n>'+esc(x.branch)+'</b><small style="font-weight:700;color:'+(x.num?'#15803d':'#6a7b90')+'">'+(x.num?'O‘quvchilarga ko‘rinadi':'Kiritilmagan, o‘quvchilarda chiqmaydi')+'</small></div>'+
     '<label>Karta raqami<input name="num" inputmode="numeric" autocomplete="off" placeholder="0000 0000 0000 0000" value="'+esc(g4(x.num))+'"></label><label>Karta egasi<input name="holder" autocomplete="off" maxlength="60" placeholder="Ism va familiya" value="'+esc(x.holder)+'"></label>'+
     '<button class="sg-add" type="submit">Saqlash</button>'+(x.num?'<button class="sg-b del" type="button" data-pc-off style="flex:0 0 auto">Olib tashlash</button>':'')+'<p role="alert" style="flex:1 0 100%;margin:0;color:#c43636;font-size:13px" data-pc-err></p></form>'}).join('')+
   (d.log.length?'<h3 style="margin:18px 0 8px">O‘zgarishlar tarixi</h3><div class="sg-hols">'+d.log.map(function(l){return '<div class="sg-hol" data-pc-log><div><b data-noi18n>'+esc(l.branch)+'</b><small><span>'+esc(tail(l.old))+'</span> → <span>'+esc(tail(l['new']))+'</span></small><small data-noi18n>'+esc(l.holder)+'</small><small data-noi18n>'+esc(when(l.at))+(l.by?' · '+esc(l.by):'')+'</small></div></div>'}).join('')+'</div>':'');
  el.querySelectorAll('[data-pc-form]').forEach(function(f){var n=f.elements.num,er=f.querySelector('[data-pc-err]'),br=f.dataset.pcForm;
   n.addEventListener('input',function(){var k=dig(n.value.slice(0,n.selectionStart)).length,v=g4(dig(n.value).slice(0,16));n.value=v;var i=0;while(k>0&&i<v.length){if(v[i]!==' ')k--;i++}n.setSelectionRange(i,i);er.textContent=''});
   var send=function(num,holder){return Promise.resolve(cl().rpc('pay_card_set',{p_branch:br,p_num:num,p_holder:holder})).then(function(r){if(r.error)return err(r);if(el.isConnected)paint(el,r.data);try{window.directorToast&&directorToast(num?'Karta saqlandi.':'Karta olib tashlandi.')}catch(e){}return ''},function(){return err()})};
   f.onsubmit=function(e){e.preventDefault();var v=dig(n.value),h=f.elements.holder.value.trim().replace(/\s+/g,' ');
    if(v.length!==16){er.textContent='Karta raqami 16 ta raqamdan iborat bo‘lsin.';n.focus();return}if(!h){er.textContent='Karta egasining ismini yozing.';f.elements.holder.focus();return}
    ask('Kartani tekshiring','<p style="margin:0">Shu filial o‘quvchilari pulni shu kartaga o‘tkazadi. Raqamni kartangiz bilan solishtiring.</p><p style="margin:0" data-noi18n><b>'+esc(br)+'</b></p><div data-noi18n data-pc-check style="'+NUM+'">'+g4(v)+'</div><p style="margin:0" data-noi18n><b>'+esc(h)+'</b></p>'+(luhn(v)?'':'<p style="margin:0;padding:10px 12px;border-radius:10px;background:#fff8e6;color:#6b5a1f" data-pc-warn>⚠ Raqamda xato bo‘lishi mumkin: u karta raqamlari qoidasiga to‘g‘ri kelmadi.</p>'),'To‘g‘ri, saqlash',function(){return send(v,h)})};
   var off=f.querySelector('[data-pc-off]');if(off)off.onclick=function(){ask('Karta olib tashlansinmi?','<p style="margin:0">Karta shu filial o‘quvchilariga ko‘rinmay qoladi. Keyin qayta kiritish mumkin.</p><p style="margin:0" data-noi18n><b>'+esc(br)+'</b></p>','Olib tashlash',function(){return send('','')})}})}
 function ask(title,inner,yes,run){var d=document.createElement('dialog');d.className='settings-dialog sg-dialog';
  d.innerHTML='<form><header><b>'+title+'</b><button type="button" data-x aria-label="Yopish">×</button></header>'+inner+'<p class="settings-form-error" role="alert"></p><div style="display:flex;gap:10px;flex-wrap:wrap"><button class="sg-add" type="submit" data-pc-yes>'+yes+'</button><button class="sg-b" type="button" data-x style="flex:0 0 auto">Orqaga</button></div></form>';
  document.body.append(d);d.querySelectorAll('[data-x]').forEach(function(b){b.onclick=function(){d.close()}});d.addEventListener('close',function(){d.remove()});
  d.querySelector('form').onsubmit=function(e){e.preventDefault();var b=d.querySelector('[data-pc-yes]');b.disabled=true;run().then(function(m){if(!m){d.close();return}b.disabled=false;d.querySelector('.settings-form-error').textContent=m})};d.showModal()}

 return {html:html,admin:admin};
})();
